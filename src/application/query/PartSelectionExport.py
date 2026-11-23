from collections import Counter, defaultdict
from contextlib import closing
from csv import Error as CSVError
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic
from typing import Literal

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.ExperimentMetadata import iterRecordIdentities
from infrastructure.database.StaticResource import ExistingStaticResource
from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable
from infrastructure.relationship.PartSelection import (
    PartSelectionIndexReader, SelectionIndexLimitExceeded, SelectionRootNotFound,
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
_READ_FAILURES = (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration, CSVError,
                  RecursionError, ContextTypeUnsupportedException)


class ExportBudgetExceeded(ValueError):
    pass


class ExportRootUnavailable(ValueError):
    def __init__(self, ID: int, code: str):
        super().__init__(code)
        self.ID = ID
        self.code = code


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


def _scope(index: PartSelectionIndexReader, roots: tuple[int, ...], expanded: bool,
           budget: _ReadBudget) -> tuple[dict[int, set[int]], list[SelectionRecord]]:
    structural = defaultdict(set)
    records = {}
    for row in index.links(roots, expanded, budget.limits.maxLinks):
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
    directExperiments = {record.experimentID for record in direct}
    directContexts = structuralIDs | {record.contextID for record in direct}
    directMethods = {record.methodID for record in direct}
    return ExpansionAdditions(
        sum(record.recordIndex is not None for record in records)
        - sum(record.recordIndex is not None for record in direct),
        sum(item.ID not in directExperiments for item in experiments),
        sum(item.ID not in directContexts for item in contexts),
        sum(item.ID not in directMethods for item in methods),
    )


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

    def prepare(self, rootPartIDs: list[int], relationMode: RelationMode) -> PartSelectionExport:
        if (not rootPartIDs or any(type(ID) is not int or ID <= 0 for ID in rootPartIDs)
                or relationMode not in {"direct", "context-expanded"}):
            raise ValueError("Invalid part selection.")
        roots = tuple(sorted(set(rootPartIDs)))
        try:
            with partSelectionSnapshot(self.index) as index:
                return self._read(index, roots, relationMode)
        except SelectionIndexLimitExceeded as error:
            raise ExportBudgetExceeded(str(error)) from error
        except SelectionRootNotFound as error:
            raise ExportRootUnavailable(error.ID, "missing") from error

    def _read(self, index: PartSelectionIndexReader, roots: tuple[int, ...],
              mode: RelationMode) -> PartSelectionExport:
        budget = _ReadBudget(self.limits)
        structural, records = _scope(index, roots, mode == "context-expanded", budget)
        expectedByExperiment = defaultdict(list)
        for record in records:
            expectedByExperiment[record.experimentID].append(record)
        if index.experimentRecordCount(list(expectedByExperiment)) > self.limits.maxSourceRecords:
            raise ExportBudgetExceeded("source_records")
        coverageIssues = [] if index.identityCoverageReady() else [
            SelectionIssue("scope", None, "identity_coverage_unknown"),
        ]
        preferences = self._preferences()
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
        for ID in roots:
            part, failure = _detail(parts, ID, partFiles, budget)
            if part is None or part.ID != ID:
                raise ExportRootUnavailable(ID, failure or "identity_mismatch")
            rootParts.append(part)
        issues = []
        selectedExperiments = []
        for ID, expected in expectedByExperiment.items():
            experiment = _readExperiment(experiments, ID, expected, budget, issues)
            if experiment is not None:
                selectedExperiments.append(experiment)
        coverageIssues.extend(issue for issue in issues if issue.code == "unverified_record")
        structuralIDs = set().union(*structural.values())
        contextIDs = tuple(sorted(structuralIDs | {record.contextID for record in records if record.contextID}))
        methodIDs = tuple(sorted({record.methodID for record in records if record.methodID}))
        contextRepo = contexts.repository
        methodRepo = methods.repository
        selectedContexts = self._related(contexts, "context", contextIDs, issues, budget,
                                         lambda ID: _contextFiles(contextRepo, ID))
        foundContextPartIDs = {item.ID: _unitPartIDs(item.unit) for item in selectedContexts
                               if item.ID in structuralIDs}
        unverified = {contextID for rootID, contextSet in structural.items() for contextID in contextSet
                      if str(rootID) not in foundContextPartIDs.get(contextID, set())}
        for contextID in sorted(unverified):
            issue = SelectionIssue("context", contextID, "unverified_structure")
            issues.append(issue)
            coverageIssues.append(issue)
        selectedMethods = self._related(methods, "method", methodIDs, issues, budget,
                                        lambda ID: (methodRepo.metaFilename, methodRepo.operationFilename,
                                                    methodRepo.referenceFilename))
        additions = (_additions(records, structuralIDs, selectedExperiments, selectedContexts, selectedMethods)
                     if mode == "context-expanded" else ExpansionAdditions(0, 0, 0, 0))
        budget.checkTime()
        return PartSelectionExport(index.generation, preferences, roots, mode, rootParts,
                                   selectedExperiments, selectedContexts, selectedMethods,
                                   contextIDs, structuralIDs, methodIDs, records, issues, coverageIssues, additions)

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
