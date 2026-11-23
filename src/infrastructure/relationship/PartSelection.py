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


@contextmanager
def partSelectionSnapshot(index: RelationshipIndex) -> Iterator[PartSelectionIndexReader]:
    """Keep relationship rows and subsequent synchronized source reads in one generation."""
    with index._readySnapshot() as (generation, connection):
        yield PartSelectionIndexReader(generation, connection)
