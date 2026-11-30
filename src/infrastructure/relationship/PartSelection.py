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


_GROUPS = (("direct-records", "directRecords"), ("structural-contexts", "structuralContexts"),
           ("context-records", "contextRecords"))
_SELECTED_ROOTS = "entityType='part' AND entityID IN (SELECT value FROM json_each(?))"
_SELECTED_LINKS = " FROM links WHERE " + _SELECTED_ROOTS + " AND kind IN (SELECT value FROM json_each(?))"


def _bindings(roots: tuple[int, ...], expanded: bool) -> tuple[str, str]:
    groups = _GROUPS if expanded else _GROUPS[:2]
    return json.dumps([str(ID) for ID in roots]), json.dumps([kind for kind, _ in groups])


def _identityKey(field: Literal["experimentID", "contextID", "methodID"]) -> str:
    value = f"CAST(json_extract(payload, '$.{field}') AS TEXT)"
    return (f"CASE WHEN json_type(payload, '$.{field}') IN ('text', 'integer') "
            f"AND length({value}) BETWEEN 1 AND 20 AND {value} NOT GLOB '*[^0-9]*' "
            f"THEN NULLIF(ltrim({value}, '0'), '') END")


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

    def _linkCounts(self, rootPartIDs: tuple[int, ...], expanded: bool,
                    maxLinks: int, rootIDs: str) -> dict[tuple[int, str], int]:
        with closing(self._connection.execute(
            "SELECT entityID, counts FROM entities WHERE " + _SELECTED_ROOTS, (rootIDs,),
        )) as rows:
            countsByRoot = {str(ID): json.loads(counts) for ID, counts in rows}
        groups = _GROUPS if expanded else _GROUPS[:2]
        expected = {}
        for ID in rootPartIDs:
            if str(ID) not in countsByRoot:
                raise SelectionRootNotFound(ID)
            for kind, name in groups:
                count = countsByRoot[str(ID)][name]
                if type(count) is not int or count < 0:
                    raise RelationshipIndexUnavailable("Invalid selected relationship count.")
                expected[ID, kind] = count
        if sum(expected.values()) > maxLinks:
            raise SelectionIndexLimitExceeded("relationship_rows")
        return expected

    @staticmethod
    def _decode(rootID: int, kind: str, payload: str) -> IndexedSelectionLink:
        row = json.loads(payload)
        try:
            return IndexedSelectionLink(
                rootID, kind, positiveID(row.get("contextID")),
                positiveID(row.get("experimentID")), row.get("recordID"),
                row.get("recordIndex"), methodReferenceID(row.get("methodID")),
            )
        except ValueError as error:
            raise RelationshipIndexUnavailable("Invalid object identity in selected scope.") from error

    def links(self, rootPartIDs: tuple[int, ...], expanded: bool,
              maxLinks: int) -> Iterator[IndexedSelectionLink]:
        bindings = _bindings(rootPartIDs, expanded)
        expected = self._linkCounts(rootPartIDs, expanded, maxLinks, bindings[0])
        with closing(self._connection.execute(
            "SELECT entityID, kind, payload" + _SELECTED_LINKS + " ORDER BY entityID, kind, ordinal",
            bindings,
        )) as rows:
            for ID, kind, payload in rows:
                rootID = int(ID)
                expected[rootID, kind] -= 1
                if expected[rootID, kind] < 0:
                    raise RelationshipIndexUnavailable("Selected relationship rows exceed the published count.")
                yield self._decode(rootID, kind, payload)
        if any(expected.values()):
            raise RelationshipIndexUnavailable("Selected relationship rows are missing.")

    def checkBatchScope(self, roots: tuple[int, ...], expanded: bool, maxLinks: int) -> None:
        bindings = _bindings(roots, expanded)
        expected = self._linkCounts(roots, expanded, maxLinks, bindings[0])
        with closing(self._connection.execute(
            "SELECT entityID, kind, COUNT(*)" + _SELECTED_LINKS + " GROUP BY entityID, kind", bindings,
        )) as rows:
            actual = {(int(ID), kind): count for ID, kind, count in rows}
        if actual != {member: count for member, count in expected.items() if count}:
            raise RelationshipIndexUnavailable("Selected relationship rows do not match published counts.")

    def batchExperimentLinks(self, roots: tuple[int, ...], expanded: bool,
                             IDs: tuple[int, ...]) -> Iterator[IndexedSelectionLink]:
        key = _identityKey("experimentID")
        with closing(self._connection.execute(
            "SELECT entityID, kind, payload" + _SELECTED_LINKS
            + f" AND (kind='structural-contexts' OR {key} IN (SELECT value FROM json_each(?)))"
            + " ORDER BY entityID, kind, ordinal",
            (*_bindings(roots, expanded), json.dumps([str(ID) for ID in IDs])),
        )) as rows:
            for rootID, kind, payload in rows:
                yield self._decode(int(rootID), kind, payload)

    def batchRelatedMembers(self, roots: tuple[int, ...], expanded: bool,
                            field: Literal["contextID", "methodID"],
                            IDs: tuple[int, ...]) -> Iterator[tuple[int, str, int]]:
        key = _identityKey(field)
        with closing(self._connection.execute(
            f"SELECT DISTINCT entityID, kind, {key} AS objectID" + _SELECTED_LINKS
            + " AND (" + ("kind<>'structural-contexts' AND " if field == "methodID" else "")
            + "objectID IN (SELECT value FROM json_each(?)))",
            (*_bindings(roots, expanded), json.dumps([str(ID) for ID in IDs])),
        )) as rows:
            for rootID, kind, ID in rows:
                yield int(rootID), kind, int(ID)

    def experimentMethodID(self, experimentID: int) -> int | None:
        with closing(self._connection.execute(
            "SELECT json_extract(payload,'$.methodId') FROM experiments WHERE ID=?", (experimentID,)
        )) as rows:
            row = rows.fetchone()
        return methodReferenceID(row[0]) if row else None

    def experimentRecordCounts(self, experimentIDs: tuple[int, ...]) -> dict[int, int]:
        with closing(self._connection.execute(
            "SELECT ID, json_extract(payload, '$.recordCount') FROM experiments "
            "WHERE ID IN (SELECT value FROM json_each(?))", (json.dumps(experimentIDs),),
        )) as rows:
            return {ID: count for ID, count in rows if type(count) is int and count >= 0}

    def hasDirectExperiments(self, partID: int) -> bool:
        with closing(self._connection.execute(
            "SELECT counts FROM entities WHERE entityType='part' AND entityID=?", (str(partID),)
        )) as rows:
            row = rows.fetchone()
        if row is None:
            raise SelectionRootNotFound(partID)
        count = json.loads(row[0]).get("directRecords")
        if type(count) is not int or count < 0:
            raise RelationshipIndexUnavailable("Invalid direct relationship count.")
        return count > 0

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
