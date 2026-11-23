from contextlib import closing, contextmanager
from dataclasses import dataclass
import json
from typing import Iterator, Literal

from .Index import RelationshipIndex, RelationshipIndexUnavailable


class SelectionIndexLimitExceeded(ValueError):
    pass


class SelectionRootNotFound(ValueError):
    def __init__(self, ID: int):
        super().__init__(ID)
        self.ID = ID


@dataclass(frozen=True)
class IndexedSelectionLink:
    rootPartID: int
    kind: Literal["direct-records", "structural-contexts", "context-records"]
    contextID: int | None
    experimentID: int | None
    recordID: str | None
    recordIndex: int | None
    methodID: int | None


@dataclass(frozen=True)
class IndexedExperimentRecord:
    contextID: int | None
    recordID: str | None
    recordIndex: int
    methodID: int | None
    partIDs: tuple[int, ...]
    name: str
    unit: str
    value: int | float | bool | str | None


def positiveID(value: object) -> int | None:
    if value is None or value == "":
        return None
    if type(value) is int:
        ID = value
    elif isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 20:
        ID = int(value)
    else:
        raise ValueError("Invalid indexed object identity.")
    return ID if ID > 0 else None


def methodReferenceID(value: object) -> int | None:
    # Old experiment metadata serializes an unknown registration as 'None'.
    return None if value == "None" else positiveID(value)


class PartSelectionIndexReader:
    def __init__(self, generation: str, connection):
        self.generation = generation
        self._connection = connection

    def identityCoverageReady(self) -> bool:
        with closing(self._connection.execute(
            "SELECT name, value FROM metadata WHERE name IN (?,?)",
            ("associationSummaryStatus", "associationSummaryRevision"),
        )) as rows:
            metadata = dict(rows)
        return (metadata.get("associationSummaryStatus") == "ready"
                and metadata.get("associationSummaryRevision") == "1")

    def links(self, rootPartIDs: tuple[int, ...], expanded: bool,
              maxLinks: int) -> Iterator[IndexedSelectionLink]:
        rootIDs = json.dumps([str(ID) for ID in rootPartIDs])
        query = "entityType='part' AND entityID IN (SELECT value FROM json_each(?))"
        with closing(self._connection.execute(
            "SELECT entityID, counts FROM entities WHERE " + query, (rootIDs,),
        )) as rows:
            countsByRoot = {str(ID): json.loads(counts) for ID, counts in rows}
        kinds = ["direct-records", "structural-contexts"]
        countNames = ["directRecords", "structuralContexts"]
        if expanded:
            kinds.append("context-records")
            countNames.append("contextRecords")
        expected = {}
        for ID in rootPartIDs:
            if str(ID) not in countsByRoot:
                raise SelectionRootNotFound(ID)
            for kind, name in zip(kinds, countNames):
                count = countsByRoot[str(ID)][name]
                if type(count) is not int or count < 0:
                    raise RelationshipIndexUnavailable("Invalid selected relationship count.")
                expected[ID, kind] = count
        if sum(expected.values()) > maxLinks:
            raise SelectionIndexLimitExceeded("relationship_rows")
        with closing(self._connection.execute(
            "SELECT entityID, kind, payload FROM links WHERE " + query
            + " AND kind IN (SELECT value FROM json_each(?)) ORDER BY entityID, kind, ordinal",
            (rootIDs, json.dumps(kinds)),
        )) as rows:
            for ID, kind, payload in rows:
                rootID = int(ID)
                expected[rootID, kind] -= 1
                if expected[rootID, kind] < 0:
                    raise RelationshipIndexUnavailable("Selected relationship rows exceed the published count.")
                row = json.loads(payload)
                try:
                    yield IndexedSelectionLink(
                        rootID, kind, positiveID(row.get("contextID")),
                        positiveID(row.get("experimentID")), row.get("recordID"),
                        row.get("recordIndex"), methodReferenceID(row.get("methodID")),
                    )
                except ValueError as error:
                    raise RelationshipIndexUnavailable("Invalid object identity in selected scope.") from error
        if any(expected.values()):
            raise RelationshipIndexUnavailable("Selected relationship rows are missing.")

    def experimentRecordCount(self, experimentIDs: list[int]) -> int:
        with closing(self._connection.execute(
            "SELECT SUM(json_extract(payload, '$.recordCount')) FROM experiments "
            "WHERE ID IN (SELECT value FROM json_each(?))", (json.dumps(experimentIDs),),
        )) as rows:
            return rows.fetchone()[0] or 0

    def directExperimentRecords(self, partID: int, experimentID: int, maxLinks: int,
                                *, firstOnly: bool = False) -> Iterator[IndexedExperimentRecord]:
        """Read scoped direct links while bounding the range visited by SQLite."""
        with closing(self._connection.execute(
            "SELECT counts FROM entities WHERE entityType='part' AND entityID=?",
            (str(partID),),
        )) as rows:
            counts = rows.fetchone()
        if counts is None:
            raise SelectionRootNotFound(partID)
        count = json.loads(counts[0]).get("directRecords")
        if type(count) is not int or count < 0:
            raise RelationshipIndexUnavailable("Invalid direct relationship count.")
        if count > maxLinks:
            raise SelectionIndexLimitExceeded("relationship_rows")
        with closing(self._connection.execute(
            """SELECT payload FROM links
            WHERE entityType='part' AND entityID=? AND kind='direct-records'
                AND CASE WHEN json_valid(payload) THEN json_extract(payload, '$.experimentID') IN (?,?) ELSE 1 END
            ORDER BY ordinal LIMIT ?""",
            (str(partID), str(experimentID), experimentID, count + 1),
        )) as rows:
            for ordinal, (payload,) in enumerate(rows):
                if ordinal >= count:
                    raise RelationshipIndexUnavailable("Direct relationship rows exceed the published count.")
                row = json.loads(payload)
                try:
                    # Older JSON payloads with nonfinite values can still carry a usable experiment ID.
                    if positiveID(row["experimentID"]) != experimentID:
                        continue
                    parts = tuple(sorted(positiveID(value) for value in row["partIDs"]))
                    contextID = positiveID(row["contextID"])
                    methodID = methodReferenceID(row["methodID"])
                    recordID, position = row["recordID"], row["recordIndex"]
                    name, unit, value = row["name"], row["unit"], row["value"]
                except (ValueError, TypeError, KeyError) as error:
                    raise RelationshipIndexUnavailable("Invalid identity in a direct relationship.") from error
                if (partID not in parts or any(value is None for value in parts)
                        or type(position) is not int or position < 0
                        or (recordID is not None and not isinstance(recordID, str))
                        or not isinstance(name, str) or not isinstance(unit, str)
                        or type(value) not in (int, float, bool, str, type(None))):
                    raise RelationshipIndexUnavailable("Invalid record scope in a direct relationship.")
                yield IndexedExperimentRecord(contextID, recordID, position, methodID, parts, name, unit, value)
                if firstOnly:
                    return


@contextmanager
def partSelectionSnapshot(index: RelationshipIndex) -> Iterator[PartSelectionIndexReader]:
    """Keep relationship rows and subsequent synchronized source reads in one generation."""
    with index._readySnapshot() as (generation, connection):
        yield PartSelectionIndexReader(generation, connection)
