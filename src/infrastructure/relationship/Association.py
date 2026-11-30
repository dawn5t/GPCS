"""Bounded SQL projections of existing relationship rows."""
from contextlib import contextmanager
from dataclasses import dataclass
import json
import sqlite3
from typing import Iterator, Literal

from .Index import RelationshipIndex, RelationshipIndexUnavailable, RelationshipNotFound
from .PartSelection import SelectionIndexLimitExceeded


class AssociationSummaryUnavailable(RelationshipIndexUnavailable):
    pass


@dataclass
class AssociationRow:
    experimentId: int
    name: str
    relation: Literal['direct', 'context']
    recordId: str | None
    recordIndex: int
    contextId: str | None
    contextName: str | None
    methodId: str | None
    methodName: str | None
    missing: list[str]


@dataclass
class AssociationIndexPage:
    generation: str
    direct: int
    context: int
    partial: bool
    items: list[AssociationRow]


@dataclass
class IndexedExperimentSummary:
    ID: int
    name: str
    recordCount: int | None


@contextmanager
def experimentSummariesSnapshot(index: RelationshipIndex, IDs: list[int]) -> Iterator[tuple[str, list[IndexedExperimentSummary]]]:
    with index.generationSnapshot() as generation:
        connection = None
        try:
            connection = sqlite3.connect(index.filename.as_uri() + '?mode=ro', uri=True)
            placeholders = ','.join('?' for identity in IDs)
            # Only scalars cross the storage boundary; records never enter Python.
            rows = connection.execute(
                f"SELECT ID,json_extract(payload,'$.name'),json_extract(payload,'$.recordCount') FROM experiments WHERE ID IN ({placeholders}) ORDER BY ID", IDs)
            items = [IndexedExperimentSummary(row[0], row[1], row[2]) for row in rows]
            yield generation, items
        except (OSError, sqlite3.Error, KeyError, TypeError) as error:
            raise RelationshipIndexUnavailable('Experiment summary index is unavailable; rebuild explicitly.') from error
        finally:
            if connection is not None:
                connection.close()


@contextmanager
def associationSnapshot(index: RelationshipIndex, partId: int, relation: str,
                        pageSize: int, offset: int, *,
                        maxLinks: int | None = None) -> Iterator[AssociationIndexPage]:
    with index.generationSnapshot() as generation:
        connection = None
        try:
            connection = sqlite3.connect(index.filename.as_uri() + '?mode=ro', uri=True)
            metadata = dict(connection.execute('SELECT name,value FROM metadata'))
            if (metadata.get('associationSummaryStatus') != 'ready'
                    or metadata.get('associationSummaryRevision') != '1'):
                raise AssociationSummaryUnavailable('Association summaries require an unambiguous source rebuild.')
            entity = connection.execute('SELECT partial,counts FROM entities WHERE entityType=? AND entityID=?', ('part', str(partId))).fetchone()
            if entity is None:
                raise RelationshipNotFound(f'part {partId} was not found.')
            if maxLinks is not None:
                published = json.loads(entity[1])
                direct, context = published['directRecords'], published['contextRecords']
                if any(type(count) is not int or count < 0 for count in (direct, context)):
                    raise RelationshipIndexUnavailable('Association counts are unavailable.')
                if direct + context > maxLinks:
                    raise SelectionIndexLimitExceeded('relationship_rows')
            # Rank entire real rows, never combine independent MIN values into false evidence.
            cte = """
                WITH ranked AS (
                SELECT payload, kind, CAST(json_extract(payload,'$.experimentID') AS INTEGER) AS experiment,
                ROW_NUMBER() OVER (PARTITION BY CAST(json_extract(payload,'$.experimentID') AS INTEGER)
                  ORDER BY CASE kind WHEN 'direct-records' THEN 0 ELSE 1 END, ordinal) AS rank
                FROM links WHERE entityType='part' AND entityID=? AND kind IN ('direct-records','context-records'))
            """
            counts = dict(connection.execute(cte + 'SELECT kind,COUNT(*) FROM ranked WHERE rank=1 GROUP BY kind', (str(partId),)))
            kind = {'direct': 'direct-records', 'context': 'context-records'}.get(relation)
            rows = connection.execute(cte + 'SELECT payload,kind FROM ranked WHERE rank=1 AND (? IS NULL OR kind=?) ORDER BY experiment LIMIT ? OFFSET ?',
                                      (str(partId), kind, kind, pageSize, offset))
            items = []
            for payload, rowKind in rows:
                value = json.loads(payload)
                items.append(AssociationRow(int(value['experimentID']), value['experimentName'],
                    'direct' if rowKind == 'direct-records' else 'context', value['recordID'],
                    value['recordIndex'], value['contextID'], value['contextName'],
                    value['methodID'], value['methodName'], list(value['missing'])))
            yield AssociationIndexPage(generation, counts.get('direct-records', 0), counts.get('context-records', 0), bool(entity[0]), items)
        except (OSError, sqlite3.Error, KeyError, TypeError, json.JSONDecodeError) as error:
            raise RelationshipIndexUnavailable('Association index is missing or corrupt; rebuild explicitly.') from error
        finally:
            if connection is not None:
                connection.close()
