from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from csv import Error as CSVError
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic
from typing import Iterable, Literal

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.ExperimentMetadata import iterRecordIdentities
from infrastructure.database.StaticResource import ExistingStaticResource
from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable
from infrastructure.relationship.PartSelection import (
    IndexedSelectionLink, PartSelectionIndexReader, SelectionIndexLimitExceeded, SelectionRootNotFound,
    methodReferenceID, partSelectionSnapshot, positiveID,
)
from model.context.ContextException import ContextTypeUnsupportedException
from model.context.ContextRepository import BaseContextRepository
from model.experiment.ExperimentException import ExperimentNotFoundException
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.method.MethodRepository import BaseMethodRepository
from model.part.PartRepository import BasePartRepository
from .Context import ContextQuery, ContextView
from .Experiment import ExperimentQuery, ExperimentView
from .Method import MethodQuery, MethodView
from .Part import PartQuery, PartView
from .StrengthDisplay import StrengthDisplayPreferences


RelationMode = Literal["direct", "context-expanded"]
BatchEntity = Literal["parts", "experiments", "contexts", "methods"]
MAX_BATCH_EXPERIMENTS = 8
MAX_BATCH_OBJECTS = 32
SPLITTABLE_READ_LIMITS = frozenset({
    "measurement_projection", "measurement_distribution", "source_bytes", "source_records", "read_deadline",
})
_BATCH_RECORD_THRESHOLD = 8_192
_BATCH_SOURCE_THRESHOLD = 16_384
_READ_FAILURES = (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration, CSVError,
                  RecursionError, ContextTypeUnsupportedException)


class ExportBudgetExceeded(ValueError):
    pass


class ExportRootUnavailable(ValueError):
    def __init__(self, ID: int, code: str):
        super().__init__(code)
        self.ID = ID
        self.code = code


class SelectionVersionChanged(ValueError):
    pass


class SelectionBatchOutOfScope(ValueError):
    pass


@dataclass(frozen=True)
class SelectionExportLimits:
    maxLinks: int = 100_000
    maxSourceRecords: int = 100_000
    maxFileBytes: int = 32 * 1024**2
    maxSourceBytes: int = 128 * 1024**2
    maxDistributionEntries: int = 250_000
    maxProjectionBytes: int = 32 * 1024**2
    readSeconds: float = 10


@dataclass(frozen=True)
class SelectionVersion:
    generation: str
    strengthPreferencesVersion: str


@dataclass(frozen=True)
class SelectionIssue:
    entityType: str
    ID: int | None
    code: str
    recordID: str | None = None
    sourcePosition: int | None = None


@dataclass(frozen=True)
class SelectionMatch:
    rootPartID: int
    kind: Literal["direct", "context"]
    contextID: int | None = None


@dataclass
class SelectionRecord:
    experimentID: int
    recordID: str | None
    sourcePosition: int
    contextID: int | None
    methodID: int | None
    matches: list[SelectionMatch] = field(default_factory=list)
    recordIndex: int | None = None


@dataclass(frozen=True)
class ExpansionAdditions:
    records: int
    experiments: int
    contexts: int
    methods: int


@dataclass(frozen=True)
class RelatedSelectionIDs:
    experiments: tuple[int, ...] = ()
    contexts: tuple[int, ...] = ()
    methods: tuple[int, ...] = ()


@dataclass(frozen=True)
class ExpectedSelection:
    parts: tuple[int, ...]
    related: RelatedSelectionIDs


MatchEvidence = tuple[int, Literal["direct", "context"], int | None]
RecordEvidence = tuple[int, str | None, int | None, int | None, tuple[MatchEvidence, ...]]


@dataclass(frozen=True)
class ExperimentSelectionEvidence:
    ID: int
    sourceRecords: int | None
    records: tuple[RecordEvidence, ...]


@dataclass(frozen=True)
class PartSelectionPlan:
    version: SelectionVersion
    rootPartIDs: tuple[int, ...]
    relationMode: RelationMode
    expected: ExpectedSelection
    directExpected: RelatedSelectionIDs
    experimentEvidence: tuple[ExperimentSelectionEvidence, ...]
    coverageIssues: tuple[SelectionIssue, ...]


@dataclass
class PartSelectionDetails:
    parts: list[PartView]
    experiments: list[ExperimentView]
    contexts: list[ContextView]
    methods: list[MethodView]
    recordScope: list[SelectionRecord]
    issues: list[SelectionIssue]
    coverageIssues: list[SelectionIssue]


@dataclass
class PartSelectionBatch:
    version: SelectionVersion
    rootPartIDs: tuple[int, ...]
    strengthPreferences: StrengthDisplayPreferences
    details: PartSelectionDetails
    structuralContextIDs: set[int]


@dataclass
class PartSelectionExport:
    generation: str
    strengthPreferences: StrengthDisplayPreferences
    rootPartIDs: tuple[int, ...]
    relationMode: RelationMode
    parts: list[PartView]
    experiments: list[ExperimentView]
    contexts: list[ContextView]
    methods: list[MethodView]
    contextIDs: tuple[int, ...]
    structuralContextIDs: set[int]
    methodIDs: tuple[int, ...]
    recordScope: list[SelectionRecord]
    issues: list[SelectionIssue]
    coverageIssues: list[SelectionIssue]
    expandedAdditions: ExpansionAdditions


class _ReadBudget:
    def __init__(self, limits: SelectionExportLimits):
        self.limits = limits
        self.deadline = monotonic() + limits.readSeconds
        self.bytes = 0
        self.records = 0
        self.distributionEntries = 0
        self.projectionBytes = 0

    def checkTime(self) -> None:
        if monotonic() > self.deadline:
            raise ExportBudgetExceeded("read_deadline")

    def checkFiles(self, directory: str, names: tuple[str, ...]) -> None:
        self.checkTime()
        folder = Path(directory)
        for name in names:
            try:
                size = (folder / name).stat().st_size
            except FileNotFoundError:
                continue
            self.bytes += size
            if size > self.limits.maxFileBytes or self.bytes > self.limits.maxSourceBytes:
                raise ExportBudgetExceeded("source_bytes")

    def readIdentities(self, directory: str) -> list[str | None]:
        identities = []
        with closing(iterRecordIdentities(directory)) as rows:
            for identity in rows:
                self.records += 1
                if self.records > self.limits.maxSourceRecords:
                    raise ExportBudgetExceeded("source_records")
                identities.append(identity)
        self.checkTime()
        return identities

    def checkMeasureProjection(self, experiment, selected) -> None:
        # Conditions and distributions can be shared in storage and copied in the export.
        sizes = {}

        def charge(measure):
            identity = id(measure)
            if identity not in sizes:
                value = measure.value.value
                width = 96 + 4 * (len(measure.name) + len(str(measure.unit)))
                if isinstance(value, str):
                    width += 4 * len(value)
                distribution = measure.value.distribution
                points = 0 if distribution is None else len(distribution.values())
                sizes[identity] = (width + 32 * points, points)
            width, points = sizes[identity]
            self.distributionEntries += points
            self.projectionBytes += width
            if self.distributionEntries > self.limits.maxDistributionEntries:
                raise ExportBudgetExceeded("measurement_distribution")
            if self.projectionBytes > self.limits.maxProjectionBytes:
                raise ExportBudgetExceeded("measurement_projection")

        for measure in experiment.globalEnvironment:
            charge(measure)
        for record in selected:
            self.checkTime()
            charge(record.result)
            for measure in record.environment:
                charge(measure)
        self.checkTime()


def _scope(links: Iterable[IndexedSelectionLink],
           budget: _ReadBudget) -> tuple[dict[int, set[int]], list[SelectionRecord]]:
    structural = defaultdict(set)
    records = {}
    for row in links:
        budget.checkTime()
        if row.kind == "structural-contexts":
            if row.contextID is None:
                raise RelationshipIndexUnavailable("Invalid structural context in selected scope.")
            structural[row.rootPartID].add(row.contextID)
            continue
        if row.experimentID is None or type(row.recordIndex) is not int or row.recordIndex < 0:
            raise RelationshipIndexUnavailable("Invalid measurement identity in selected scope.")
        identity = ("id", row.recordID) if row.recordID is not None else ("position", row.recordIndex)
        key = (row.experimentID, identity)
        if key not in records:
            records[key] = SelectionRecord(row.experimentID, row.recordID, row.recordIndex,
                                           row.contextID, row.methodID)
        record = records[key]
        if (record.sourcePosition, record.contextID, record.methodID) != (
            row.recordIndex, row.contextID, row.methodID
        ):
            raise RelationshipIndexUnavailable("Conflicting measurement identities in selected scope.")
        match = (SelectionMatch(row.rootPartID, "direct") if row.kind == "direct-records"
                 else SelectionMatch(row.rootPartID, "context", row.contextID))
        if match not in record.matches:
            record.matches.append(match)
    for record in records.values():
        for match in record.matches:
            if match.kind == "context" and match.contextID not in structural[match.rootPartID]:
                raise RelationshipIndexUnavailable("Expanded record has no selected structural context.")
    return structural, sorted(records.values(), key=lambda record: (record.experimentID, record.sourcePosition))


def _detail(query, ID: int, filenames: tuple[str, ...], budget: _ReadBudget):
    if not query.exists(ID):
        return None, "missing"
    try:
        budget.checkFiles(query.repository.database.dataDirectory(ID), filenames)
        result = query.viewDetail(ID)
    except ExportBudgetExceeded:
        raise
    except _READ_FAILURES:
        return None, "unreadable"
    budget.checkTime()
    return (result, None) if result.successful else (None, "unreadable")


def _sourceMatch(scope: SelectionRecord, record, methodID: int | None) -> bool:
    if record.gene is None or positiveID(record.gene.contextID) != scope.contextID or methodID != scope.methodID:
        return False
    return all(match.rootPartID in record.gene.partIDs if match.kind == "direct"
               else scope.contextID is not None and match.contextID == scope.contextID
               for match in scope.matches)


def _readExperiment(query: ExperimentQuery, ID: int, expected: list[SelectionRecord],
                    budget: _ReadBudget, issues: list[SelectionIssue]) -> ExperimentView | None:
    repo = query.repository
    directory = repo.database.dataDirectory(ID)
    try:
        budget.checkFiles(directory, (repo.metaFilename, repo.measureFilename, repo.geneFilename,
                                      repo.environmentFilename, repo.resultFilename,
                                      repo.globalEnvironmentFilename, repo.referenceFilename))
        rawIDs = budget.readIdentities(directory)
        experiment = repo.retrieveByID(ID)
        methodID = methodReferenceID(experiment.methodID)
    except ExportBudgetExceeded:
        raise
    except (FileNotFoundError, ExperimentNotFoundException):
        issues.append(SelectionIssue("experiment", ID, "missing"))
        return None
    except _READ_FAILURES:
        issues.append(SelectionIssue("experiment", ID, "unreadable"))
        return None
    budget.checkTime()
    byID = {record.ID or None: position for position, record in enumerate(experiment.records)}
    rawCounts = Counter(rawIDs)
    positionsAgree = rawIDs == [record.ID or None for record in experiment.records]
    selectedPositions = []
    for evidence in expected:
        position = evidence.sourcePosition if evidence.recordID is None else byID.get(evidence.recordID)
        if (position is not None and rawCounts[evidence.recordID] == 1
                and evidence.sourcePosition < len(rawIDs)
                and rawIDs[evidence.sourcePosition] == evidence.recordID
                and (evidence.recordID is not None or positionsAgree)
                and _sourceMatch(evidence, experiment.records[position], methodID)):
            evidence.recordIndex = position + 1
            selectedPositions.append(position)
        else:
            issues.append(SelectionIssue("record", ID, "unverified_record", evidence.recordID,
                                         evidence.sourcePosition))
    selected = [experiment.records[pos] for pos in sorted(selectedPositions)]
    try:
        budget.checkMeasureProjection(experiment, selected)
        result = query.projectDetail(experiment, selected)
    except ExportBudgetExceeded:
        raise
    except _READ_FAILURES:
        for evidence in expected:
            evidence.recordIndex = None
        issues.append(SelectionIssue("experiment", ID, "unreadable"))
        return None
    if result.methodID == "None":
        result.methodID = None
        issues.append(SelectionIssue("experiment", ID, "method_registration_unknown"))
    return result


def _unitPartIDs(unit) -> set[str]:
    if unit is None:
        return set()
    result = {str(ref.ID) for ref in unit.references
              if ref.referenceType == "internal" and ref.namespace == "part"}
    for child in unit.subunits:
        result.update(_unitPartIDs(child))
    return result


def _contextFiles(repo, ID: int) -> tuple[str, ...]:
    if repo.hasUnitFiles(repo.database.dataDirectory(ID)):
        return repo.metaFilename, repo.unitFilename, repo.referenceFilename
    return (repo.metaFilename,)


def _additions(records, structuralIDs, experiments, contexts, methods) -> ExpansionAdditions:
    direct = [record for record in records if any(match.kind == "direct" for match in record.matches)]
    directIDs = _relatedIDs(direct, structuralIDs)
    directExperiments = set(directIDs.experiments)
    directContexts = set(directIDs.contexts)
    directMethods = set(directIDs.methods)
    return ExpansionAdditions(
        sum(record.recordIndex is not None for record in records)
        - sum(record.recordIndex is not None for record in direct),
        sum(item.ID not in directExperiments for item in experiments),
        sum(item.ID not in directContexts for item in contexts),
        sum(item.ID not in directMethods for item in methods),
    )


def _relatedIDs(records: list[SelectionRecord], structuralIDs: set[int]) -> RelatedSelectionIDs:
    return RelatedSelectionIDs(
        tuple(sorted({record.experimentID for record in records})),
        tuple(sorted(structuralIDs | {record.contextID for record in records if record.contextID is not None})),
        tuple(sorted({record.methodID for record in records if record.methodID is not None})),
    )


def _groupRecords(records: list[SelectionRecord]) -> dict[int, list[SelectionRecord]]:
    grouped = defaultdict(list)
    for record in records:
        grouped[record.experimentID].append(record)
    return grouped


def _experimentEvidence(records: list[SelectionRecord],
                        sourceCounts: dict[int, int]) -> tuple[ExperimentSelectionEvidence, ...]:
    def evidence(record: SelectionRecord) -> RecordEvidence:
        matches = ((match.rootPartID, match.kind, match.contextID) for match in record.matches)
        return (record.sourcePosition, record.recordID, record.contextID, record.methodID,
                tuple(sorted(matches, key=lambda match: (match[0], match[1], match[2] or 0))))

    return tuple(ExperimentSelectionEvidence(ID, sourceCounts.get(ID), tuple(map(evidence, rows)))
                 for ID, rows in _groupRecords(records).items())


def _indexCoverage(index: PartSelectionIndexReader) -> list[SelectionIssue]:
    return [] if index.identityCoverageReady() else [SelectionIssue("scope", None, "identity_coverage_unknown")]


class PartSelectionExportQuery:
    def __init__(self, config: BaseServiceConfig, limits: SelectionExportLimits | None = None):
        self.config = config
        self.index = RelationshipIndex(config.staticResource)
        self.limits = limits or SelectionExportLimits()

    def _preferences(self) -> StrengthDisplayPreferences:
        return StrengthDisplayPreferences(self.config.staticResource.staticPath, versioned=True)

    def version(self) -> SelectionVersion:
        with self.index.generationSnapshot() as generation:
            return SelectionVersion(generation, self._preferences().version)

    @contextmanager
    def _snapshot(self, rootPartIDs: list[int], relationMode: RelationMode):
        if (not rootPartIDs or any(type(ID) is not int or ID <= 0 for ID in rootPartIDs)
                or relationMode not in {"direct", "context-expanded"}):
            raise ValueError("Invalid part selection.")
        roots = tuple(sorted(set(rootPartIDs)))
        try:
            with partSelectionSnapshot(self.index) as index:
                yield index, roots, _ReadBudget(self.limits)
        except SelectionIndexLimitExceeded as error:
            raise ExportBudgetExceeded(str(error)) from error
        except SelectionRootNotFound as error:
            raise ExportRootUnavailable(error.ID, "missing") from error

    def prepare(self, rootPartIDs: list[int], relationMode: RelationMode) -> PartSelectionExport:
        with self._snapshot(rootPartIDs, relationMode) as (index, roots, budget):
            structural, records = _scope(index.links(roots, relationMode == "context-expanded",
                                                     self.limits.maxLinks), budget)
            return self._read(index, roots, relationMode, structural, records, self._preferences(), budget)

    def begin(self, rootPartIDs: list[int], relationMode: RelationMode
              ) -> tuple[PartSelectionPlan, PartSelectionExport | None]:
        with self._snapshot(rootPartIDs, relationMode) as (index, roots, budget):
            structural, records = _scope(index.links(roots, relationMode == "context-expanded",
                                                     self.limits.maxLinks), budget)
            preferences = self._preferences()
            structuralIDs = set().union(*structural.values())
            related = _relatedIDs(records, structuralIDs)
            sourceCounts = index.experimentRecordCounts(related.experiments)
            direct = [record for record in records if any(match.kind == "direct" for match in record.matches)]
            plan = PartSelectionPlan(
                SelectionVersion(index.generation, preferences.version), roots, relationMode,
                ExpectedSelection(roots, related), _relatedIDs(direct, structuralIDs),
                _experimentEvidence(records, sourceCounts), tuple(_indexCoverage(index)),
            )
            budget.checkTime()
            if len(records) > _BATCH_RECORD_THRESHOLD or sum(sourceCounts.values()) > _BATCH_SOURCE_THRESHOLD:
                return plan, None
            try:
                return plan, self._read(index, roots, relationMode, structural, records, preferences, budget)
            except ExportBudgetExceeded as error:
                if str(error) not in SPLITTABLE_READ_LIMITS:
                    raise
                return plan, None

    def readBatch(self, rootPartIDs: list[int], relationMode: RelationMode, version: SelectionVersion,
                  entity: BatchEntity, ids: list[int]) -> PartSelectionBatch:
        maximum = MAX_BATCH_EXPERIMENTS if entity == "experiments" else MAX_BATCH_OBJECTS
        if (entity not in {"parts", "experiments", "contexts", "methods"} or not ids or len(ids) > maximum
                or any(type(ID) is not int or ID <= 0 for ID in ids) or ids != sorted(set(ids))):
            raise SelectionBatchOutOfScope("Invalid selection batch.")
        IDs = tuple(ids)
        expanded = relationMode == "context-expanded"
        with self._snapshot(rootPartIDs, relationMode) as (index, roots, budget):
            preferences = self._preferences()
            current = SelectionVersion(index.generation, preferences.version)
            if current != version:
                raise SelectionVersionChanged("The selected data has changed.")
            index.checkBatchScope(roots, expanded, self.limits.maxLinks)
            budget.checkTime()
            parts = ()
            related = RelatedSelectionIDs()
            records = []
            structural = defaultdict(set)
            if entity == "parts":
                members = set(roots)
                parts = IDs
            elif entity == "experiments":
                _, records = _scope(index.batchExperimentLinks(roots, expanded, IDs), budget)
                members = {record.experimentID for record in records}
                related = RelatedSelectionIDs(experiments=IDs)
            else:
                field = "contextID" if entity == "contexts" else "methodID"
                members = set()
                for root, kind, ID in index.batchRelatedMembers(roots, expanded, field, IDs):
                    budget.checkTime()
                    members.add(ID)
                    if kind == "structural-contexts":
                        structural[root].add(ID)
                related = (RelatedSelectionIDs(contexts=IDs) if entity == "contexts"
                           else RelatedSelectionIDs(methods=IDs))
            if not members.issuperset(IDs):
                raise SelectionBatchOutOfScope("Batch objects are outside the selected relationships.")
            details = self._readDetails(index, parts, records, related, structural, budget)
            return PartSelectionBatch(current, roots, preferences, details, set().union(*structural.values()))

    def _read(self, index: PartSelectionIndexReader, roots: tuple[int, ...], mode: RelationMode,
              structural: dict[int, set[int]], records: list[SelectionRecord],
              preferences: StrengthDisplayPreferences, budget: _ReadBudget) -> PartSelectionExport:
        structuralIDs = set().union(*structural.values())
        related = _relatedIDs(records, structuralIDs)
        coverageIssues = _indexCoverage(index)
        details = self._readDetails(index, roots, records, related, structural, budget)
        coverageIssues.extend(details.coverageIssues)
        additions = (_additions(records, structuralIDs, details.experiments, details.contexts, details.methods)
                     if mode == "context-expanded" else ExpansionAdditions(0, 0, 0, 0))
        budget.checkTime()
        return PartSelectionExport(index.generation, preferences, roots, mode,
                                   details.parts, details.experiments, details.contexts, details.methods,
                                   related.contexts, structuralIDs, related.methods, records, details.issues,
                                   coverageIssues, additions)

    def _readDetails(self, index: PartSelectionIndexReader, partIDs: tuple[int, ...],
                     records: list[SelectionRecord], related: RelatedSelectionIDs,
                     structural: dict[int, set[int]], budget: _ReadBudget) -> PartSelectionDetails:
        if (related.experiments
                and sum(index.experimentRecordCounts(related.experiments).values()) > self.limits.maxSourceRecords):
            raise ExportBudgetExceeded("source_records")
        config = self.config
        static = config.staticResource
        parts = PartQuery(config, repository=BasePartRepository(ExistingStaticResource(static, "part")))
        experiments = ExperimentQuery(config, repository=BaseExperimentRepository(ExistingStaticResource(static, "experiment")))
        contexts = ContextQuery(config, repository=BaseContextRepository(ExistingStaticResource(static, "context")))
        methods = MethodQuery(config, repository=BaseMethodRepository(ExistingStaticResource(static, "method")))
        partRepo = parts.repository
        partFiles = (partRepo.metaFilename, partRepo.functionalityFilename, partRepo.measureFilename,
                     partRepo.sequenceFilename, partRepo.referenceFilename)
        rootParts = []
        for ID in partIDs:
            part, failure = _detail(parts, ID, partFiles, budget)
            if part is None or part.ID != ID:
                raise ExportRootUnavailable(ID, failure or "identity_mismatch")
            rootParts.append(part)
        issues = []
        selectedExperiments = []
        for ID, expected in _groupRecords(records).items():
            experiment = _readExperiment(experiments, ID, expected, budget, issues)
            if experiment is not None:
                selectedExperiments.append(experiment)
        coverageIssues = [issue for issue in issues if issue.code == "unverified_record"]
        structuralIDs = set().union(*structural.values())
        contextRepo = contexts.repository
        methodRepo = methods.repository
        selectedContexts = self._related(contexts, "context", related.contexts, issues, budget,
                                         lambda ID: _contextFiles(contextRepo, ID))
        foundContextPartIDs = {item.ID: _unitPartIDs(item.unit) for item in selectedContexts
                               if item.ID in structuralIDs}
        unverified = {contextID for rootID, contextSet in structural.items() for contextID in contextSet
                      if str(rootID) not in foundContextPartIDs.get(contextID, set())}
        for contextID in sorted(unverified):
            issue = SelectionIssue("context", contextID, "unverified_structure")
            issues.append(issue)
            coverageIssues.append(issue)
        selectedMethods = self._related(methods, "method", related.methods, issues, budget,
                                        lambda ID: (methodRepo.metaFilename, methodRepo.operationFilename,
                                                    methodRepo.referenceFilename))
        budget.checkTime()
        return PartSelectionDetails(rootParts, selectedExperiments, selectedContexts, selectedMethods,
                                    records, issues, coverageIssues)

    @staticmethod
    def _related(query, entity, IDs, issues, budget, filenames):
        items = []
        for ID in IDs:
            item, failure = _detail(query, ID, filenames(ID), budget)
            if item is None or item.ID != ID:
                issues.append(SelectionIssue(entity, ID, failure or "identity_mismatch"))
            else:
                items.append(item)
        return items
