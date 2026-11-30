"""Query unique experimental associations and verify representative source evidence."""
import base64
from dataclasses import dataclass
import hashlib
import json
import os
from typing import Literal

from infrastructure.config.Service import BaseServiceConfig
from .SelectionRead import ExportBudgetExceeded, SelectionExportLimits, SelectionReadBudget
from infrastructure.database.StaticResource import ContextDB, ExistingStaticResource, ExperimentDB
from infrastructure.database.ExperimentMetadata import readExperimentMetadata, readRecordGeneIndex, readSourceName
from infrastructure.relationship.Association import associationSnapshot, AssociationRow
from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable, normalizeID
from infrastructure.relationship.PartSelection import SelectionIndexLimitExceeded
from model.experiment.GeneCollectionFatory import GeneListFactory
from model.context.ContextReader import ContextReader
from model.context.Context import BaseContext
from model.context.Unit import BaseUnitIterator


class AssociationCursorExpired(ValueError):
    pass


@dataclass
class AssociationCounts:
    directExperiments: int
    contextExperiments: int
    allExperiments: int


@dataclass
class AssociationEvidence:
    recordId: str | None
    recordIndex: int
    contextId: int | None


@dataclass
class AssociationItem:
    experimentId: int
    name: str
    relation: Literal['direct', 'context']
    methodId: int | None
    methodName: str | None
    methodState: Literal['registered', 'unregistered', 'missing', 'unknown']
    methodSourceState: Literal['absent', 'null', 'empty', 'zero', 'id', 'unknown']
    evidence: AssociationEvidence
    missing: list[Literal['method', 'context', 'part']]


@dataclass
class AssociationPage:
    partId: int
    generation: str
    items: list[AssociationItem]
    total: int
    counts: AssociationCounts
    hasMore: bool
    nextCursor: str | None
    partial: bool


class AssociationQuery:
    def __init__(self, config: BaseServiceConfig = None, *, readLimits: SelectionExportLimits | None = None):
        self.config = config or BaseServiceConfig()
        static = self.config.staticResource
        self.index = RelationshipIndex(static)
        self.readLimits = readLimits
        if readLimits is None:
            self.experimentsDB = ExperimentDB(static)
            self.contextsReader = ContextReader(ContextDB(static))
        else:
            self.experimentsDB = ExistingStaticResource(static, 'experiment')
            self.contextsReader = ContextReader(ExistingStaticResource(static, 'context'))

    def experiments(self, partId: int, relation: str = 'all', pageSize: int = 20,
                    cursor: str | None = None) -> AssociationPage:
        if type(partId) is not int or partId <= 0:
            raise ValueError('partId must be a positive integer.')
        if relation not in ('all', 'direct', 'context') or type(pageSize) is not int or not 1 <= pageSize <= 50:
            raise ValueError('Invalid relation or pageSize.')
        # This hash binds a cursor to this canonical data root. It is not authorization.
        scope = hashlib.sha256(os.path.normcase(str(self.index.root)).encode()).hexdigest()
        offset, previous = 0, None
        if cursor is not None:
            try:
                if not isinstance(cursor, str) or len(cursor) > 8192:
                    raise ValueError('Invalid cursor length.')
                previous = json.loads(base64.b64decode(cursor.encode('ascii'), altchars=b'-_', validate=True))
                if (previous['partId'] != partId or previous['relation'] != relation or previous['pageSize'] != pageSize
                        or type(previous['offset']) is not int or not 0 <= previous['offset'] <= 9223372036854775807
                        or not isinstance(previous['generation'], str) or not isinstance(previous['scope'], str)):
                    raise ValueError('Cursor parameters changed.')
                offset = previous['offset']
            except (ValueError, KeyError, TypeError, UnicodeError) as error:
                raise ValueError('Invalid association cursor.') from error
        budget = SelectionReadBudget(self.readLimits) if self.readLimits is not None else None
        maxLinks = self.readLimits.maxLinks if self.readLimits is not None else None
        try:
            return self._page(partId, relation, pageSize, offset, previous, scope, budget, maxLinks)
        except SelectionIndexLimitExceeded as error:
            raise ExportBudgetExceeded(str(error)) from error

    def _page(self, partId, relation, pageSize, offset, previous, scope, budget, maxLinks) -> AssociationPage:
        with associationSnapshot(self.index, partId, relation, pageSize, offset, maxLinks=maxLinks) as page:
            if previous and (previous['generation'] != page.generation or previous['scope'] != scope):
                raise AssociationCursorExpired('Dataset changed; restart the query.')
            total = page.direct + page.context if relation == 'all' else page.direct if relation == 'direct' else page.context
            if offset > total:
                raise ValueError('Cursor exceeds the result set.')
            contexts: dict[str, BaseContext | None] = {}
            try:
                if self._sourceName('part', partId, budget) is None:
                    raise ValueError('Part source changed.')
                items = [self.verify(partId, row, contexts, budget=budget) for row in page.items]
            except ExportBudgetExceeded:
                raise
            except (OSError, ValueError, KeyError, TypeError, LookupError, StopIteration) as error:
                raise RelationshipIndexUnavailable('Association source changed; rebuild explicitly.') from error
            hasMore = offset + len(items) < total
            continuation = None
            if hasMore:
                payload = dict(partId=partId, relation=relation, pageSize=pageSize,
                               offset=offset + len(items), generation=page.generation, scope=scope)
                continuation = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
            return AssociationPage(partId, page.generation, items, total,
                AssociationCounts(page.direct, page.context, page.direct + page.context), hasMore, continuation, page.partial)

    def _sourceName(self, kind: str, ID: int | str, budget: SelectionReadBudget | None) -> str | None:
        directory = str(self.index.root / kind / str(ID))
        if budget is not None:
            budget.checkFiles(directory, ('meta.txt',))
        return readSourceName(directory)

    def verify(self, partId: int, row: AssociationRow, contexts: dict[str, BaseContext | None],
               *, budget: SelectionReadBudget | None = None) -> AssociationItem:
        database = self.experimentsDB
        if not database.exists(row.experimentId):
            raise ValueError('Experiment no longer exists.')
        directory = database.dataDirectory(row.experimentId)
        onRow = None
        if budget is not None:
            budget.checkFiles(directory, ('meta.txt', 'result.tsv', 'gene.tsv'))
            onRow = lambda: budget.checkSourceRows(1)
        metadata = readExperimentMetadata(directory)
        if metadata.name != row.name or metadata.indexedMethod != row.methodId:
            raise ValueError('Indexed experiment metadata changed.')
        geneIndex = readRecordGeneIndex(directory, row.recordIndex, row.recordId, onRow=onRow)
        # Keep the existing first-occurrence gene deduplication semantics.
        genes = GeneListFactory.createFromFile(os.path.join(directory, 'gene.tsv'))
        gene = genes[geneIndex] if geneIndex is not None else None
        contextId = normalizeID(gene.contextID) if gene else None
        if contextId != row.contextId:
            raise ValueError('Record context changed.')
        missing = []
        if contextId is not None:
            if contextId not in contexts:
                if budget is not None:
                    reader = self.contextsReader
                    budget.checkFiles(reader.database.dataDirectory(int(contextId)),
                                      (reader.metaFilename, reader.unitFilename, reader.referenceFilename))
                contexts[contextId] = self.contextsReader.retrieveByID(int(contextId)) if self.contextsReader.exists(int(contextId)) else None
            context = contexts[contextId]
            if context is None:
                missing.append('context')
            elif context.name != row.contextName:
                raise ValueError('Context name changed.')
        else:
            context = None
        if row.relation == 'direct':
            if not gene or str(partId) not in {normalizeID(value) for value in gene.partIDs}:
                raise ValueError('Direct relationship changed.')
        else:
            if context is None or context.unit is None or not any(
                    reference.referenceType == 'internal' and reference.namespace == 'part' and normalizeID(reference.ID) == str(partId)
                    for unit in BaseUnitIterator(context.unit) for reference in unit.references):
                raise ValueError('Context relationship changed.')
        if gene and any(self._sourceName('part', value, budget) is None for value in gene.partIDs):
            missing.append('part')
        methodName = None
        if metadata.methodSourceState in ('null', 'empty'):
            methodState = 'unregistered'
        elif metadata.methodSourceState in ('absent', 'zero', 'unknown'):
            methodState = 'unknown'
            if row.methodId is not None and metadata.methodSourceState != 'absent':
                missing.append('method')
        else:
            methodName = self._sourceName('method', metadata.methodId, budget)
            if methodName is not None:
                methodState = 'registered'
            else:
                missing.append('method')
                methodState = 'missing'
        if methodName != row.methodName or set(missing) != set(row.missing):
            raise ValueError('Indexed source availability changed.')
        if budget is not None:
            budget.checkProjection(256 + 6 * (len(row.name) + len(methodName or '') + len(row.recordId or '')))
            budget.checkTime()
        return AssociationItem(row.experimentId, row.name, row.relation, metadata.methodId,
            methodName, methodState, metadata.methodSourceState,
            AssociationEvidence(row.recordId, row.recordIndex, int(contextId) if contextId is not None else None), list(missing))
