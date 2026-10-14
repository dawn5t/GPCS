"""Rebuildable relationship projections; source repositories remain authoritative.

All repository writes and explicit rebuilds share a per-dataset SQLite lock.
A durable dirty generation is published BEFORE touching source files. Readers
never scan source folders or build an index, and fail closed while dirty/busy.
"""
from contextlib import contextmanager
from functools import wraps
import json
import os
from pathlib import Path
import sqlite3
import uuid


class RelationshipNotFound(LookupError):
    pass


class RelationshipIndexUnavailable(RuntimeError):
    pass


class RelationshipInvalidQuery(ValueError):
    pass


SCHEMA_VERSION = 1
KINDS = {
    "part": {"direct-records": "directRecords",
             "structural-contexts": "structuralContexts",
             "context-records": "contextRecords"},
    "context": {"records": "records", "structural-parts": "structuralParts"},
}


def normalizeID(value: object) -> str | None:
    return None if value is None or value == "" else str(value)


def identityOrder(value: object) -> tuple:
    text = str(value)
    try:
        return (0, int(text), text)
    except ValueError:
        return (1, 0, text)


class RelationshipIndex:
    def __init__(self, config):
        self.root = Path(config.staticPath).resolve()
        self.directory = self.root / ".relationships"
        self.filename = self.directory / "index.sqlite3"
        self.stateFile = self.directory / "state.json"
        self.lockFile = self.directory / "coordination.sqlite3"

    @contextmanager
    def coordinate(self, writing: bool = False):
        """Cross-process coordination; queries fail promptly during a writer."""
        connection = None
        try:
            if writing:
                self.directory.mkdir(parents=True, exist_ok=True)
                connection = sqlite3.connect(self.lockFile, timeout=30)
            else:
                connection = sqlite3.connect(
                    self.lockFile.as_uri() + "?mode=rw", uri=True, timeout=0.05)
            connection.execute("BEGIN IMMEDIATE")
        except (OSError, sqlite3.Error) as error:
            if connection is not None:
                connection.close()
            raise RelationshipIndexUnavailable(
                "Relationship index is unavailable or busy; rebuild explicitly.") from error
        try:
            yield
        finally:
            connection.rollback()
            connection.close()

    def writeState(self, status: str, generation: str) -> None:
        temporary = self.directory / ("state-" + uuid.uuid4().hex + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as output:
                json.dump({"status": status, "generation": generation,
                           "source": os.path.normcase(str(self.root)),
                           "schema": SCHEMA_VERSION}, output)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.stateFile)
        finally:
            temporary.unlink(missing_ok=True)

    @contextmanager
    def mutation(self):
        with self.coordinate(writing=True):
            self.writeState("dirty", uuid.uuid4().hex)
            yield

    def view(self, entityType: str, ID: object, kind: str,
             page: int = 1, pageSize: int = 10) -> dict:
        if entityType not in KINDS or kind not in KINDS[entityType]:
            raise RelationshipInvalidQuery("Invalid relationship entity type or kind.")
        if isinstance(ID, bool) or not isinstance(ID, (str, int)):
            raise RelationshipInvalidQuery("Entity ID must be a positive integer.")
        textID = str(ID)
        if not textID.isascii() or not textID.isdigit() or int(textID) <= 0:
            raise RelationshipInvalidQuery("Entity ID must be a positive integer.")
        textID = str(int(textID))
        if type(page) is not int or page < 1 or type(pageSize) is not int or not 1 <= pageSize <= 50:
            raise RelationshipInvalidQuery("Page must be positive; pageSize must be 1 through 50.")
        if (page - 1) * pageSize > 9223372036854775807:
            raise RelationshipInvalidQuery("Page exceeds the supported range.")
        with self.coordinate():
            connection = None
            try:
                state = json.loads(self.stateFile.read_text(encoding="utf-8"))
                source = os.path.normcase(str(self.root))
                if (state["status"] != "ready" or state["schema"] != SCHEMA_VERSION
                        or state["source"] != source):
                    raise RelationshipIndexUnavailable("Relationship index requires an explicit rebuild.")
                connection = sqlite3.connect(self.filename.as_uri() + "?mode=ro", uri=True)
                metadata = dict(connection.execute("SELECT name, value FROM metadata"))
                if (metadata.get("generation") != state["generation"]
                        or metadata.get("source") != source
                        or metadata.get("schema") != str(SCHEMA_VERSION)):
                    raise RelationshipIndexUnavailable("Relationship index generation does not match.")
                entity = connection.execute(
                    "SELECT counts, partial FROM entities WHERE entityType=? AND entityID=?",
                    (entityType, textID)).fetchone()
                if entity is None:
                    raise RelationshipNotFound(f"{entityType} {textID} was not found.")
                counts = json.loads(entity[0])
                total = counts[KINDS[entityType][kind]]
                rows = connection.execute(
                    "SELECT payload FROM links WHERE entityType=? AND entityID=? AND kind=? "
                    "ORDER BY ordinal LIMIT ? OFFSET ?",
                    (entityType, textID, kind, pageSize, (page - 1) * pageSize)).fetchall()
                return {"entityType": entityType, "entityID": textID, "kind": kind,
                        "indexVersion": state["generation"], "counts": counts,
                        "items": [json.loads(row[0]) for row in rows],
                        "pagination": {"page": page, "pageSize": pageSize,
                                       "total": total, "hasMore": page * pageSize < total},
                        "partial": bool(entity[1])}
            except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as error:
                raise RelationshipIndexUnavailable(
                    "Relationship index is missing or corrupt; rebuild explicitly.") from error
            finally:
                if connection is not None:
                    connection.close()

    def rebuild(self) -> dict:
        """Publish one complete generation atomically; failure leaves it dirty."""
        with self.coordinate(writing=True):
            generation = uuid.uuid4().hex
            self.writeState("dirty", generation)
            temporary = self.directory / ("build-" + generation + ".sqlite3")
            connection = None
            try:
                connection = sqlite3.connect(temporary)
                connection.executescript("""
                    CREATE TABLE metadata(name TEXT PRIMARY KEY, value TEXT NOT NULL);
                    CREATE TABLE entities(entityType TEXT, entityID TEXT,
                        counts TEXT NOT NULL, partial INTEGER NOT NULL,
                        PRIMARY KEY(entityType, entityID));
                    CREATE TABLE links(entityType TEXT, entityID TEXT, kind TEXT,
                        ordinal INTEGER, payload TEXT NOT NULL,
                        PRIMARY KEY(entityType, entityID, kind, ordinal));
                """)
                connection.executemany("INSERT INTO metadata VALUES (?,?)", [
                    ("generation", generation), ("schema", str(SCHEMA_VERSION)),
                    ("source", os.path.normcase(str(self.root)))])
                entityCount, recordCount = self._populate(connection)
                connection.commit()
                if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise RelationshipIndexUnavailable("Built index failed integrity check.")
                connection.close()
                connection = None
                os.replace(temporary, self.filename)
                self.writeState("ready", generation)
                return {"indexVersion": generation, "entities": entityCount,
                        "records": recordCount, "status": "ready"}
            except Exception as error:
                if isinstance(error, RelationshipIndexUnavailable):
                    raise
                raise RelationshipIndexUnavailable(
                    "Relationship rebuild failed; index remains dirty.") from error
            finally:
                if connection is not None:
                    connection.close()
                temporary.unlink(missing_ok=True)

    def _populate(self, connection: sqlite3.Connection) -> tuple[int, int]:
        # Imports are deferred to avoid repository/decorator import cycles.
        from infrastructure.config.Database import BaseDatabaseConfig
        from infrastructure.database.StaticResource import ContextDB, ExperimentDB
        from infrastructure.file.Metafile import BaseMetafile
        from model.context.ContextRepository import BaseContextRepository
        from model.context.Unit import BaseUnitIterator
        from model.experiment.ExperimentRepository import BaseExperimentRepository

        def names(namespace):
            folder = self.root / namespace
            if not folder.exists():
                return {}
            return {str(int(path.name)): BaseMetafile(str(path / "meta.txt")).get(["name"])["name"]
                    for path in sorted(folder.iterdir(), key=lambda path: identityOrder(path.name))
                    if path.is_dir() and path.name.isascii() and path.name.isdigit()}

        partNames = names("part")
        contextNames = names("context")
        methodNames = names("method")
        config = BaseDatabaseConfig(str(self.root))
        # Rebuild holds the writer lock, so these membership snapshots stay
        # valid and avoid re-enumerating entire folders for every retrieve.
        class RebuildContextDB(ContextDB):
            def exists(self, ID):
                return str(ID) in contextNames

        class RebuildExperimentDB(ExperimentDB):
            def __init__(self, config):
                super().__init__(config)
                self.sourceIDs = super().idList()
                self.sourceIDSet = set(self.sourceIDs)

            def idList(self):
                return self.sourceIDs

            def exists(self, ID):
                return ID in self.sourceIDSet

        contextRepository = BaseContextRepository(RebuildContextDB(config))
        experimentRepository = BaseExperimentRepository(RebuildExperimentDB(config))
        structuralContexts = {}
        structuralParts = {}
        for contextID in sorted(contextNames, key=identityOrder):
            context = contextRepository.retrieveByID(int(contextID))
            partIDs = set()
            if context.unit is not None:
                for unit in BaseUnitIterator(context.unit):
                    for reference in unit.references:
                        if reference.referenceType == "internal" and reference.namespace == "part":
                            partID = normalizeID(reference.ID)
                            if partID is not None:
                                partIDs.add(partID)
            structuralParts[contextID] = sorted(partIDs, key=identityOrder)
            for partID in partIDs:
                structuralContexts.setdefault(partID, []).append(contextID)

        directRecords = {}
        contextRecords = {}
        recordCount = 0
        for experimentID in experimentRepository.database.idList():
            experiment = experimentRepository.retrieveByID(experimentID)
            methodID = normalizeID(experiment.methodID)
            seen = set()
            sourceRecordIDs = {normalizeID(record.ID) for record in experiment.records}
            ordered = sorted(enumerate(experiment.records),
                             key=lambda pair: (identityOrder(normalizeID(pair[1].ID)
                                                             or pair[0]), pair[0]))
            for recordIndex, record in ordered:
                recordID = normalizeID(record.ID)
                # Typed identity avoids collision between a literal index-N ID
                # and a missing-ID position fallback.
                identity = ("id", recordID) if recordID is not None else ("index", recordIndex)
                if identity in seen:
                    continue
                seen.add(identity)
                contextID = normalizeID(record.gene.contextID) if record.gene else None
                partIDs = sorted({str(value) for value in record.gene.partIDs
                                  if normalizeID(value) is not None},
                                 key=identityOrder) if record.gene else []
                missing = []
                if contextID is not None and contextID not in contextNames:
                    missing.append("context")
                if methodID is not None and methodID not in methodNames:
                    missing.append("method")
                missingParts = [partID for partID in partIDs if partID not in partNames]
                if missingParts:
                    missing.append("part")
                keyID = recordID
                if keyID is None:
                    keyID = "index-" + str(recordIndex)
                    while keyID in sourceRecordIDs:
                        keyID += ":position"
                row = {
                    "key": str(experimentID) + ":" + keyID,
                    "experimentID": str(experimentID), "experimentName": experiment.name,
                    "recordID": recordID, "recordIndex": recordIndex,
                    "contextID": contextID, "contextName": contextNames.get(contextID),
                    "methodID": methodID, "methodName": methodNames.get(methodID),
                    "name": record.result.name, "value": record.result.value.value,
                    "unit": str(record.result.unit), "partIDs": partIDs,
                    "missing": missing, "missingPartIDs": missingParts,
                }
                recordCount += 1
                for partID in partIDs:
                    directRecords.setdefault(partID, []).append(row)
                if contextID is not None:
                    contextRecords.setdefault(contextID, []).append(row)

        def publish(entityType, entityID, groups):
            counts = {}
            partial = False
            for kind, rows in groups.items():
                counts[KINDS[entityType][kind]] = len(rows)
                partial |= any(bool(row["missing"]) for row in rows)
                connection.executemany("INSERT INTO links VALUES (?,?,?,?,?)", [
                    (entityType, entityID, kind, ordinal,
                     json.dumps(row, ensure_ascii=False, allow_nan=False))
                    for ordinal, row in enumerate(rows)])
            connection.execute("INSERT INTO entities VALUES (?,?,?,?)",
                               (entityType, entityID, json.dumps(counts), int(partial)))

        def recordOrder(row):
            return (identityOrder(row["experimentID"]),
                    identityOrder(row["recordID"] if row["recordID"] is not None
                                  else row["recordIndex"]), row["recordIndex"])

        for partID in sorted(partNames, key=identityOrder):
            direct = directRecords.get(partID, [])
            directExperiments = {row["experimentID"] for row in direct}
            contextIDs = sorted(structuralContexts.get(partID, []), key=identityOrder)
            indirect = [row for contextID in contextIDs for row in contextRecords.get(contextID, [])
                        if row["experimentID"] not in directExperiments]
            publish("part", partID, {
                "direct-records": sorted(direct, key=recordOrder),
                "structural-contexts": [
                    {"contextID": contextID, "contextName": contextNames[contextID], "missing": []}
                    for contextID in contextIDs],
                "context-records": sorted(indirect, key=recordOrder)})
        for contextID in sorted(contextNames, key=identityOrder):
            publish("context", contextID, {
                "records": sorted(contextRecords.get(contextID, []), key=recordOrder),
                "structural-parts": [
                    {"partID": partID, "partName": partNames.get(partID),
                     "missing": [] if partID in partNames else ["part"]}
                    for partID in structuralParts.get(contextID, [])]})
        return len(partNames) + len(contextNames), recordCount


def relationshipMutation(method):
    """Mark dirty before source writes and retain the lock through failures."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        index = RelationshipIndex(self.database.config)
        with index.mutation():
            return method(self, *args, **kwargs)
    return wrapped
