"""Rebuildable relationship projections; source repositories remain authoritative.

All repository writes and explicit rebuilds share a per-dataset SQLite lock.
A durable dirty generation is published BEFORE touching source files. Readers
never scan source folders or build an index, and fail closed while dirty/busy.
"""
from contextlib import closing, contextmanager
from collections.abc import Callable, Iterator
from datetime import datetime, timezone
import json
import logging
import threading
import os
from pathlib import Path
import sqlite3
from time import monotonic
import uuid
from .Mutation import MutationBatch


class RelationshipNotFound(LookupError):
    pass


class RelationshipIndexUnavailable(RuntimeError):
    pass


class RelationshipInvalidQuery(ValueError):
    pass


_batches = threading.local()
_logger = logging.getLogger(__name__)


SCHEMA_VERSION = 2
# Bound the extra field scan on an empty search while the read lock is held.
FIELD_SCAN_MAX_PROJECTIONS = 1024
FIELD_SCAN_MAX_TOTAL_BYTES = 64 * 1024 * 1024
FIELD_SCAN_MAX_PROJECTION_BYTES = 4 * 1024 * 1024
FIELD_SCAN_MAX_SECONDS = 1.25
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


class ExperimentProjectionReader:
    """Read experiment projections on the connection owned by the active snapshot."""

    def __init__(self, connection: sqlite3.Connection, candidates: sqlite3.Cursor):
        self._connection = connection
        self._candidates = candidates

    def __iter__(self) -> Iterator[dict[str, object]]:
        return (json.loads(row[0]) for row in self._candidates)

    def presentConditionFields(self, keys: set[str]) -> set[str] | None:
        """Look up normalized condition field names from the indexed table when available."""
        marker = self._connection.execute(
            "SELECT value FROM metadata WHERE name = ?", ("condition_fields_indexed",)
        ).fetchone()
        if marker is None:
            return None
        if marker[0] != "1":
            raise RelationshipIndexUnavailable("Condition field index metadata is invalid.")
        if not keys:
            return set()
        ordered = sorted(keys)
        placeholders = ",".join("?" for _ in ordered)
        rows = self._connection.execute(
            f"SELECT field FROM condition_fields WHERE field IN ({placeholders})",
            ordered,
        ).fetchall()
        return {row[0] for row in rows}

    def scanFields(self, visit: Callable[[dict[str, object]], bool]) -> bool:
        """Check bounded projections and report whether the dataset was exhausted."""
        started = monotonic()
        deadline = started + FIELD_SCAN_MAX_SECONDS
        sizeQuery = "SELECT ID, length(CAST(payload AS BLOB)) FROM experiments"
        afterID = None
        projectionsRead = 0
        bytesRead = 0
        reason = "time-limit"
        with closing(self._connection.cursor()) as rows:
            while monotonic() < deadline:
                # Seek one marker at a time so completion at a limit requires no extra body.
                if afterID is None:
                    marker = rows.execute(sizeQuery + " ORDER BY ID LIMIT 1").fetchone()
                else:
                    marker = rows.execute(sizeQuery + " WHERE ID > ? ORDER BY ID LIMIT 1", (afterID,)).fetchone()
                if monotonic() >= deadline:
                    break
                if marker is None:
                    reason = "complete"
                    break
                if projectionsRead >= FIELD_SCAN_MAX_PROJECTIONS:
                    reason = "row-limit"
                    break
                afterID, size = marker
                if size > FIELD_SCAN_MAX_PROJECTION_BYTES:
                    reason = "projection-bytes-limit"
                    break
                if bytesRead + size > FIELD_SCAN_MAX_TOTAL_BYTES:
                    reason = "total-bytes-limit"
                    break

                (payload,) = rows.execute("SELECT payload FROM experiments WHERE ID=?", (afterID,)).fetchone()
                projectionsRead += 1
                bytesRead += size
                if monotonic() >= deadline:
                    break
                projection = json.loads(payload)
                if monotonic() >= deadline:
                    break
                if visit(projection):
                    reason = "found"
                    break
        finished = monotonic()
        _logger.debug(
            "Experiment condition field scan: reason=%s rows=%d bytes=%d seconds=%.6f tailSeconds=%.6f",
            reason, projectionsRead, bytesRead, finished - started, max(0.0, finished - deadline))
        return reason == "complete"


class RelationshipIndex:
    def __init__(self, config, scanner=None, publishStrength=None):
        self.publishStrength = publishStrength
        self.scanner = scanner
        self.root = Path(config.staticPath).resolve()
        self.directory = self.root / ".relationships"
        self.filename = self.directory / "index.sqlite3"
        self.stateFile = self.directory / "state.json"
        self.lockFile = self.directory / "coordination.sqlite3"

    @staticmethod
    def newGeneration() -> str:
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        return timestamp + '-' + uuid.uuid4().hex

    @contextmanager
    def coordinate(self, writing: bool = False):
        """Share readers and exclude writers using rollback-mode SQLite locks.

        All processes for a dataset must use this protocol together. WAL cannot
        provide the reader exclusion needed while source/index files change.
        """
        connection = None
        try:
            if writing:
                self.directory.mkdir(parents=True, exist_ok=True)
                connection = sqlite3.connect(self.lockFile, timeout=30)
            else:
                connection = sqlite3.connect(
                    self.lockFile.as_uri() + "?mode=rw", uri=True, timeout=0.05)
            if connection.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                raise sqlite3.OperationalError("Relationship coordination requires DELETE journal mode.")
            connection.execute("BEGIN EXCLUSIVE" if writing else "BEGIN")
            if not writing:
                # BEGIN alone is deferred. Reading the schema acquires a shared
                # lock, including on legacy empty coordination databases.
                connection.execute("SELECT name FROM sqlite_schema").fetchall()
        except (OSError, sqlite3.Error) as error:
            if connection is not None:
                connection.close()
            raise RelationshipIndexUnavailable(
                "Relationship index is unavailable or busy; rebuild explicitly.") from error
        try:
            yield
        finally:
            try:
                connection.rollback()
            finally:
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
    def batch(self, *, eager: bool = False):
        """Synchronous, same-thread batch; never span an await.

        The default lazy mode has no filesystem effects for no-write batches.
        Eager mode locks before source reads for a complete read-modify-write
        operation, but only actual mutations invalidate or rebuild the index.
        SQLite retains coordination with other processes.
        """
        if self.scanner is None:
            raise ValueError("A relationship scanner is required for writes")
        batches = getattr(_batches, "active", None)
        if batches is None:
            batches = _batches.active = {}
        key = os.path.normcase(str(self.root))
        if key in batches:
            batch = batches[key]
            try:
                if eager:
                    batch.acquire()
                yield
            except BaseException:
                batch.failed = True
                raise
            return
        batch = MutationBatch(self)
        batches[key] = batch
        try:
            try:
                if eager:
                    batch.acquire()
                yield
            except BaseException:
                batch.failed = True
                raise
            finally:
                batch.finish()
        finally:
            del batches[key]

    @contextmanager
    def mutation(self, *, trackChanges=False):
        with self.batch():
            batch = _batches.active[os.path.normcase(str(self.root))]
            batch.begin()
            if not trackChanges:
                batch.untrackedWrite = True
            try:
                yield batch
            except BaseException:
                batch.failed = True
                raise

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

    @contextmanager
    def generationSnapshot(self) -> Iterator[str]:
        """Hold one ready dataset generation while synchronously reading source data."""
        with self._readySnapshot() as (generation, _):
            yield generation

    @contextmanager
    def _readySnapshot(self) -> Iterator[tuple[str, sqlite3.Connection]]:
        with self.coordinate():
            connection = None
            try:
                state = json.loads(self.stateFile.read_text(encoding="utf-8"))
                source = os.path.normcase(str(self.root))
                if (state["status"] != "ready" or state["schema"] != SCHEMA_VERSION
                        or state["source"] != source):
                    raise RelationshipIndexUnavailable("Dataset requires an explicit index rebuild.")
                connection = sqlite3.connect(self.filename.as_uri() + "?mode=ro", uri=True)
                with closing(connection.execute("SELECT name, value FROM metadata")) as rows:
                    metadata = dict(rows)
                if (metadata.get("generation") != state["generation"]
                        or metadata.get("source") != source
                        or metadata.get("schema") != str(SCHEMA_VERSION)):
                    raise RelationshipIndexUnavailable("Dataset generation does not match.")
                yield state["generation"], connection
            except (OSError, sqlite3.Error, KeyError, TypeError, json.JSONDecodeError) as error:
                raise RelationshipIndexUnavailable("Dataset index is missing or corrupt; rebuild explicitly.") from error
            finally:
                if connection is not None:
                    connection.close()

    @contextmanager
    def experimentSnapshot(self, hosts: list[str] | None = None) -> Iterator[tuple[str, ExperimentProjectionReader]]:
        """
        Hold a ready dataset generation and its experimental query projection.
        The caller must use the projection reader inside this scope.
        """
        with self._readySnapshot() as (generation, connection):
            try:
                if hosts:
                    placeholders = ','.join('?' for host in hosts)
                    rows = connection.execute(
                        "SELECT payload FROM experiments WHERE EXISTS (SELECT 1 FROM json_each(hosts) "
                        f"WHERE value IN ({placeholders})) ORDER BY ID", hosts)
                else:
                    rows = connection.execute("SELECT payload FROM experiments ORDER BY ID")
                with closing(rows):
                    yield generation, ExperimentProjectionReader(connection, rows)
            except (OSError, sqlite3.Error, KeyError, TypeError, json.JSONDecodeError) as error:
                raise RelationshipIndexUnavailable("Experiment search index is missing or corrupt; rebuild explicitly.") from error

    def rebuild(self) -> dict:
        """Publish one complete generation atomically; failure leaves it dirty."""
        if self.scanner is None:
            raise ValueError("A relationship scanner is required for rebuilds")
        if os.path.normcase(str(self.root)) in getattr(_batches, "active", {}):
            raise RelationshipIndexUnavailable("Cannot explicitly rebuild inside a mutation batch.")
        with self.coordinate(writing=True):
            failureStatus = "source-failed" if self._sourceUncertain() else "rebuild-failed"
            return self._rebuildLocked(failureStatus)

    def _sourceUncertain(self) -> bool:
        try:
            state = json.loads(self.stateFile.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return False
        except (OSError, ValueError):
            return True
        return (not isinstance(state, dict)
                or state.get("status") not in ("ready", "rebuild-failed")
                or state.get("source") != os.path.normcase(str(self.root))
                or state.get("schema") != SCHEMA_VERSION)

    def _rebuildLocked(self, failureStatus="rebuild-failed", *, changes=None, previousGeneration=None) -> dict:
        """Caller owns coordination; publishing never reacquires the lock."""
        generation = self.newGeneration()
        self.writeState(failureStatus, generation)
        temporary = self.directory / ("build-" + generation + ".sqlite3")
        connection = None
        try:
            connection = sqlite3.connect(temporary)
            connection.executescript("""
                CREATE TABLE metadata(name TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE experiments(ID INTEGER PRIMARY KEY, hosts TEXT NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE condition_fields(field TEXT PRIMARY KEY);
                CREATE TABLE entities(entityType TEXT, entityID TEXT,
                    counts TEXT NOT NULL, partial INTEGER NOT NULL,
                    PRIMARY KEY(entityType, entityID));
                CREATE TABLE links(entityType TEXT, entityID TEXT, kind TEXT,
                    ordinal INTEGER, payload TEXT NOT NULL,
                    PRIMARY KEY(entityType, entityID, kind, ordinal));
            """)
            connection.executemany("INSERT INTO metadata VALUES (?,?)", [
                ("generation", generation), ("schema", str(SCHEMA_VERSION)),
                ("source", os.path.normcase(str(self.root))),
                ("condition_fields_indexed", "1")])
            entityCount, recordCount, experimentParts = self._populate(connection)
            connection.commit()
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RelationshipIndexUnavailable("Built index failed integrity check.")
            strengthStatus = {}
            if self.publishStrength is not None:
                try:
                    self.publishStrength(self.directory, connection, generation, previousGeneration, changes, experimentParts)
                except Exception:
                    # A stale sidecar fails its own generation check. The relationship service stays available.
                    _logger.exception("Strength defaults publication failed for %s", self.root)
                    strengthStatus["strengthDefaults"] = "unavailable"
            connection.close()
            connection = None
            os.replace(temporary, self.filename)
            self.writeState("ready", generation)
            return {"indexVersion": generation, "entities": entityCount,
                    "records": recordCount, "status": "ready", **strengthStatus}
        except Exception as error:
            if isinstance(error, RelationshipIndexUnavailable):
                raise
            raise RelationshipIndexUnavailable(
                "Relationship rebuild failed; index remains dirty.") from error
        finally:
            if connection is not None:
                connection.close()
            temporary.unlink(missing_ok=True)

    def _populate(self, connection: sqlite3.Connection) -> tuple[int, int, dict[int, set[int]]]:
        experimentParts = {}

        def publish(entityType, entityID, groups):
            if entityType == 'association-summary-status':
                connection.executemany('INSERT INTO metadata VALUES (?,?)', groups.items())
                return
            if entityType == "experiment":
                hosts = sorted({record['host'].strip().casefold() for record in groups['records']
                                if record['host']})
                connection.execute("INSERT INTO experiments VALUES (?,?,?)", (
                    int(entityID), json.dumps(hosts, ensure_ascii=False),
                    json.dumps(groups, ensure_ascii=False, allow_nan=False)))
                conditionFields = set()
                for environment in (groups['environment'], *(record['environment'] for record in groups['records'])):
                    for measure in environment:
                        name = measure['name']
                        if not isinstance(name, str):
                            raise TypeError("Invalid condition name in experiment projection.")
                        conditionFields.add(name.casefold())
                if conditionFields:
                    connection.executemany(
                        "INSERT OR IGNORE INTO condition_fields VALUES (?)",
                        [(field,) for field in sorted(conditionFields)],
                    )
                return
            if entityType == "part" and self.publishStrength is not None:
                for row in groups["direct-records"]:
                    experimentParts.setdefault(int(row["experimentID"]), set()).add(int(entityID))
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

        entities, records = self.scanner(self.root, publish)
        return entities, records, experimentParts
