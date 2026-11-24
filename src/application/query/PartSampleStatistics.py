"""Read comparable, source-backed sample groups for one part and experiment."""
from collections import Counter, defaultdict
from collections.abc import Iterable
from contextlib import closing
from csv import Error as CSVError
from dataclasses import dataclass, field
from hashlib import sha256
import json
from itertools import chain
from math import isclose, isfinite, isnan
from statistics import mean, stdev
from typing import Literal

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExistingStaticResource
from infrastructure.relationship.Index import RelationshipIndex
from infrastructure.relationship.PartSelection import (
    IndexedExperimentRecord, SelectionIndexLimitExceeded, SelectionRootNotFound,
    partSelectionSnapshot, positiveID,
)
from model.context.ContextException import ContextNotFoundException, ContextTypeUnsupportedException
from model.context.ContextRepository import BaseContextRepository
from model.experiment.ExperimentException import ExperimentNotFoundException
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.experiment.ExperimentSource import ExperimentSource, ExperimentSourceRecord
from model.method.MethodException import MethodNotFoundException
from model.method.MethodRepository import BaseMethodRepository
from .SelectionRead import ExportBudgetExceeded, SelectionExportLimits, SelectionReadBudget


_READ_ERRORS = (OSError, UnicodeError, CSVError, ValueError, TypeError, KeyError,
                IndexError, OverflowError, StopIteration, AttributeError, RecursionError)
_REPLICATE_TYPE = "independent colonies; biological replicates"
_DATA_SOURCE = "FlowQC_RPU processed workbooks"
_MAX_SAFE_INTEGER = 2**53 - 1
_ROLE_CONDITIONS = frozenset({
    "BackgroundConstruct", "BackgroundMedian", "BackgroundNReleased", "BackgroundSampleIDs",
    "BiologicalReplicate", "BiologicalReplicateGroup", "NearOrBelowBackground", "NoiseModelOutlier",
    "NormalizationScope", "NormalizationStatus", "PartName", "PartType", "QCStatus",
    "ReferenceConstruct", "ReferenceMedian", "ReferenceMinusBackground", "ReferenceNReleased",
    "ReferenceSampleIDs", "ReplicateType",
})
ConditionValue = str | int | float | bool | None
GroupStatus = Literal["ready", "empty", "records_only", "incomplete"]


class SampleStatisticsSourceChanged(ValueError):
    pass


class SampleStatisticsScopeUnavailable(ValueError):
    pass


@dataclass(frozen=True)
class SampleStatisticsRule:
    methodFingerprint: str


@dataclass(frozen=True)
class SampleStatisticsIssue:
    code: str
    recordID: str | None = None
    sourcePosition: int | None = None
    detail: str | None = None


@dataclass(frozen=True)
class SampleStatisticsCondition:
    name: str
    value: ConditionValue
    unit: str


@dataclass
class SampleStatisticsRecord:
    id: str | None
    sourcePosition: int
    sampleID: str
    value: int | float | None
    sourceValue: str
    sourceUnit: str
    conditions: list[SampleStatisticsCondition]
    replicate: int | None
    included: bool = False
    reason: str | None = None


@dataclass
class SampleStatisticsGroup:
    id: str
    measurementName: str
    sourceUnit: str
    condition: str | None
    contextID: int | None
    contextName: str | None
    host: str | None
    partIDs: tuple[int, ...]
    referenceSampleIDs: tuple[str, ...]
    backgroundSampleIDs: tuple[str, ...]
    replicateGroup: str | None
    conditions: list[SampleStatisticsCondition]
    medium: str | None
    cultureHours: int | None
    status: GroupStatus
    n: int | None
    mean: float | None
    sd: float | None
    recordCount: int
    records: list[SampleStatisticsRecord]
    issues: list[SampleStatisticsIssue]


@dataclass
class PartSampleStatistics:
    partID: int
    experimentID: int
    experimentName: str | None
    generation: str
    methodID: int | None
    methodFingerprint: str | None
    groups: list[SampleStatisticsGroup]
    issues: list[SampleStatisticsIssue]


@dataclass(frozen=True)
class _GroupScope:
    contextID: int | None
    partIDs: tuple[int, ...]
    measurementName: str
    sourceUnit: str


@dataclass(frozen=True)
class _CoverageScope:
    contextID: int | None
    partIDs: tuple[int, ...]
    measurementName: str | None = None
    sourceUnit: str | None = None
    condition: str | None = None


@dataclass
class _Observation:
    scope: _GroupScope
    record: SampleStatisticsRecord
    values: dict[str, ConditionValue]
    comparable: list[SampleStatisticsCondition]
    referenceIDs: tuple[str, ...]
    backgroundIDs: tuple[str, ...]
    precisionLimited: bool = False
    issues: list[SampleStatisticsIssue] = field(default_factory=list)
    ambiguousGroup: bool = False

    def issue(self, code: str, detail: str | None = None) -> SampleStatisticsIssue:
        return SampleStatisticsIssue(code, self.record.id, self.record.sourcePosition, detail)


def _finite(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return isfinite(value)
    except OverflowError:
        return False


def _keyValue(value: ConditionValue) -> tuple[str, ConditionValue]:
    return type(value).__name__, value


def _conditionFields(environment) -> tuple[list[SampleStatisticsCondition], dict[str, SampleStatisticsCondition], set[str]]:
    fields = []
    matching = {}
    conflicts = set()
    for measure in sorted(environment, key=lambda item: (item.name, str(item.value), str(item.unit))):
        value = measure.value.value
        if value == "" and str(measure.unit) == "":
            continue
        if type(value) not in (str, bool, type(None)) and not _finite(value):
            value = str(value)
        condition = SampleStatisticsCondition(measure.name, value, str(measure.unit))
        fields.append(condition)
        previous = matching.get(condition.name)
        if previous is not None and (_keyValue(previous.value), previous.unit) != (_keyValue(value), condition.unit):
            conflicts.add(condition.name)
        matching[condition.name] = condition
    return fields, matching, conflicts


def _sampleIDs(value: ConditionValue) -> tuple[str, ...]:
    if not isinstance(value, str) or not value:
        return ()
    samples = [item.strip() for item in value.split(";")]
    if "" in samples or len(set(samples)) != len(samples):
        return ()
    return tuple(sorted(samples))


def _observation(source: ExperimentSourceRecord, scope: _GroupScope, globalFields) -> _Observation:
    inherited, globalValues, globalConflicts = globalFields
    fields, localValues, localConflicts = _conditionFields(source.environment or ())
    values = globalValues | localValues
    conflicts = localConflicts | (globalConflicts - localValues.keys())
    effective = sorted(
        [*fields, *(item for item in inherited if item.name not in localValues)],
        key=lambda item: item.name,
    )
    comparable = [item for item in effective if item.name not in _ROLE_CONDITIONS]
    valuesByName = {name: item.value for name, item in values.items() if name not in conflicts}
    value = (None if source.result is None or "source_measure_unverified" in source.issues
             else source.result.value.value)
    precisionLimited = type(value) is int and abs(value) > _MAX_SAFE_INTEGER
    replicate = valuesByName.get("BiologicalReplicate")
    record = SampleStatisticsRecord(source.recordID, source.position, source.sampleID,
                                    value if _finite(value) and not precisionLimited else None,
                                    source.sourceValue, source.sourceUnit,
                                    effective, replicate if type(replicate) is int and replicate > 0 else None)
    observation = _Observation(scope, record, valuesByName, comparable,
                               _sampleIDs(valuesByName.get("ReferenceSampleIDs")),
                               _sampleIDs(valuesByName.get("BackgroundSampleIDs")),
                               precisionLimited=precisionLimited)
    for code in source.issues:
        observation.issues.append(observation.issue(code))
    for name in sorted(conflicts):
        observation.issues.append(observation.issue("condition_conflict", name))
    observation.ambiguousGroup = bool(source.issues or conflicts)
    return observation


def _groupKey(observation: _Observation) -> tuple:
    values = observation.values
    # Per-sample eligibility, repeat numbers and numeric control evidence stay in the records.
    return (
        observation.scope,
        tuple((condition.name, _keyValue(condition.value), condition.unit) for condition in observation.comparable),
        observation.referenceIDs, observation.backgroundIDs,
        *(_keyValue(values.get(name)) for name in ("NormalizationScope", "BiologicalReplicateGroup")),
    )


def _scope(source: ExperimentSourceRecord) -> _GroupScope | None:
    if source.gene is None:
        return None
    try:
        partIDs = [positiveID(ID) for ID in source.gene.partIDs]
        contextID = positiveID(source.gene.contextID)
    except ValueError:
        return None
    if any(ID is None for ID in partIDs):
        return None
    return _GroupScope(contextID, tuple(sorted(partIDs)), source.measurementName, source.sourceUnit)


def _indexedScope(link: IndexedExperimentRecord) -> _GroupScope:
    return _GroupScope(link.contextID, link.partIDs, link.name, link.unit)


def _coverageScope(scope: _GroupScope, condition: str | None = None, *, verifiedMeasure=True) -> _CoverageScope:
    return _CoverageScope(scope.contextID, scope.partIDs, scope.measurementName if verifiedMeasure else None,
                          scope.sourceUnit if verifiedMeasure else None, condition)


def _coverageScopes(scope: _GroupScope, condition: str | None) -> tuple[_CoverageScope, ...]:
    return tuple(dict.fromkeys((_coverageScope(scope), _coverageScope(scope, verifiedMeasure=False),
                                _coverageScope(scope, condition),
                                _coverageScope(scope, condition, verifiedMeasure=False))))


def _conditionName(observation: _Observation) -> str | None:
    value = observation.values.get("Condition")
    return value if isinstance(value, str) and value else None


def _sameIndexRow(source: ExperimentSourceRecord, scope: _GroupScope, link: IndexedExperimentRecord,
                  methodID: int | None) -> bool:
    if source.result is None or source.recordID != link.recordID or methodID != link.methodID:
        return False
    value = source.result.value.value
    if scope != _indexedScope(link) or type(value) is not type(link.value):
        return False
    return value == link.value or (type(value) is float and isnan(value) and isnan(link.value))


def _collectObservations(partID, source, links, expectedRows, budget, enabled):
    matching = defaultdict(list)
    for link in links:
        matching[link.recordIndex].append(link)
    idCounts = Counter(row.recordID for row in source.records)
    issues = [SampleStatisticsIssue(code) for code in source.issues]
    scopedIssues = defaultdict(list)
    selected = []
    positions = set()
    for row in source.records:
        budget.checkTime()
        scope = _scope(row)
        indexed = matching.get(row.position, [])
        if scope is None:
            issues.append(SampleStatisticsIssue("source_membership_unverified", row.recordID, row.position))
            continue
        if partID not in scope.partIDs:
            continue
        selected.append((row, scope, indexed))
        positions.add(row.position)

    unmatched = [link for link in links if link.recordIndex not in positions]
    physicalPositions = {row.position for row in source.records}
    locatedMissing = {link.recordIndex for link in unmatched if link.recordIndex not in physicalPositions}
    if len(physicalPositions) + len(locatedMissing) < expectedRows:
        issues.append(SampleStatisticsIssue("source_row_missing"))
    for link in unmatched:
        code = "source_index_mismatch" if link.recordIndex in physicalPositions else "source_row_missing"
        scopedIssues[_coverageScope(_indexedScope(link))].append(
            SampleStatisticsIssue(code, link.recordID, link.recordIndex))

    # Charge shared fields for each expanded observation, as well as for its group.
    globalFields = _conditionFields(source.globalEnvironment)
    globalWidth = _fieldWidth(globalFields[0])
    observations = []
    for row, scope, indexed in selected:
        width = _fieldWidth(_conditionFields(row.environment or ())[0])
        budget.checkProjection(2 * (width + globalWidth) + 256 + 6 * (
            len(row.recordID or "") + len(row.sampleID) + len(row.sourceValue) + len(row.sourceUnit)))
        if row.result is not None and row.result.value.distribution is not None:
            budget.checkProjection(0, len(row.result.value.distribution.values()))
        observation = _observation(row, scope, globalFields)
        if idCounts[row.recordID] > 1:
            observation.issues.append(observation.issue("record_identity_conflict"))
        conflictingLinks = [link for link in indexed if not _sameIndexRow(row, scope, link, source.methodID)]
        if len(indexed) != 1 or conflictingLinks:
            observation.issues.append(observation.issue("source_index_mismatch"))
            for link in conflictingLinks:
                # The old link carries no condition, so its entire structural scope may be affected.
                scopedIssues[_coverageScope(_indexedScope(link))].append(
                    SampleStatisticsIssue("source_index_mismatch", link.recordID, link.recordIndex))
        if observation.ambiguousGroup:
            condition = None if "source_conditions_unverified" in row.issues else _conditionName(observation)
            key = _coverageScope(scope, condition, verifiedMeasure=(
                "source_measure_unverified" not in row.issues and "record_shape_invalid" not in row.issues))
            scopedIssues[key].extend(observation.issues)
        if enabled and scope.measurementName == "RPU" and scope.partIDs == (partID,):
            _recordUnresolvedComparison(observation, scopedIssues)
        observations.append(observation)
    budget.checkTime()
    return observations, issues, scopedIssues


def _fieldWidth(fields) -> int:
    return sum(96 + 6 * (len(item.name) + len(item.unit)
                         + len(item.value if isinstance(item.value, str) else str(item.value))) for item in fields)


def _issueWidth(issue: SampleStatisticsIssue) -> int:
    return 128 + 6 * (len(issue.recordID or "") + len(issue.detail or ""))


def _projectIssues(budget: SelectionReadBudget, issues: Iterable[SampleStatisticsIssue]) -> list[SampleStatisticsIssue]:
    projected = []
    seen = set()
    for issue in issues:
        if issue not in seen:
            budget.checkProjection(_issueWidth(issue))
            seen.add(issue)
            projected.append(issue)
    return projected


def _knownText(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _recordUnresolvedComparison(observation: _Observation, scopedIssues) -> None:
    values = observation.values
    origin = values.get("DataSource")
    if not _knownText(origin):
        if not observation.ambiguousGroup:
            key = _coverageScope(observation.scope, _conditionName(observation))
            scopedIssues[key].append(observation.issue("source_origin_unverified"))
        return
    _, unproven = _eligibility(observation)
    if origin != _DATA_SOURCE or not unproven:
        return
    # A row missing a grouping discriminator could belong to a verified group
    # with the same known experimental conditions.
    if (not observation.referenceIDs or not observation.backgroundIDs
            or not _knownText(values.get("BiologicalReplicateGroup"))
            or not _knownText(values.get("NormalizationScope"))
            or _conditionName(observation) is None):
        key = _coverageScope(observation.scope, _conditionName(observation))
        scopedIssues[key].append(observation.issue("comparison_evidence_missing"))


def _controlValues(observation: _Observation) -> tuple[int | float, ...] | None:
    values = observation.values
    refs = observation.referenceIDs
    backs = observation.backgroundIDs
    if not refs or not backs or set(refs) & set(backs):
        return None
    for name, expected in (("ReferenceNReleased", len(refs)), ("BackgroundNReleased", len(backs))):
        count = values.get(name)
        if type(count) is not int or count != expected:
            return None
    ref, back, delta = (values.get(name) for name in
                        ("ReferenceMedian", "BackgroundMedian", "ReferenceMinusBackground"))
    if not all(_finite(value) for value in (ref, back, delta)) or delta <= 0:
        return None
    if not isclose(ref - back, delta, rel_tol=1e-12):
        return None
    return ref, back, delta


def _eligibility(observation: _Observation) -> tuple[str | None, bool]:
    """Return exclusion reason and whether its eligibility is unproven."""
    values = observation.values
    qc, normalization = values.get("QCStatus"), values.get("NormalizationStatus")
    if not isinstance(qc, str) or not qc:
        return "qc_unverified", True
    if qc != "RELEASED_FOR_QUANTITATIVE_ANALYSIS":
        return "qc_not_released", False
    if not isinstance(normalization, str) or not normalization:
        return "normalization_unverified", True
    if normalization != "COMPUTED":
        return "normalization_not_computed", False
    if observation.record.value is None and not observation.precisionLimited:
        return "invalid_value", False
    if (_controlValues(observation) is None or not _knownText(values.get("NormalizationScope"))
            or not _knownText(values.get("BiologicalReplicateGroup")) or _conditionName(observation) is None
            or observation.scope.contextID is None):
        return "comparison_evidence_missing", True
    if (values.get("ReplicateType") != _REPLICATE_TYPE or not _knownText(observation.record.sampleID)
            or observation.record.replicate is None):
        return "independent_replicates_unverified", True
    if observation.precisionLimited:
        return "numeric_precision_unsupported", True
    return None, False


def _calculate(group: SampleStatisticsGroup, observations: list[_Observation], applicable: bool, partID: int) -> None:
    if group.issues:
        group.status = "incomplete"
        for observation in observations:
            observation.record.reason = "coverage_incomplete"
        return
    if not applicable or group.measurementName != "RPU" or group.partIDs != (partID,):
        reason = ("rule_not_applicable" if not applicable else
                  "measurement_not_supported" if group.measurementName != "RPU" else "combined_parts")
        group.issues.append(SampleStatisticsIssue(reason))
        for observation in observations:
            observation.record.reason = reason
        return

    admitted = []
    samples = set()
    replicates = set()
    controls = None
    for observation in observations:
        record = observation.record
        # Apply repeat identity checks before any QC or value exclusion.
        if record.sampleID in samples or record.replicate in replicates:
            group.issues.append(observation.issue("independent_replicates_unverified"))
        if _knownText(record.sampleID):
            samples.add(record.sampleID)
        if record.replicate is not None:
            replicates.add(record.replicate)
        reason, unproven = _eligibility(observation)
        if reason is not None:
            record.reason = reason
            if unproven:
                group.issues.append(observation.issue(reason))
            continue
        recordControls = _controlValues(observation)
        if controls is not None and controls != recordControls:
            group.issues.append(observation.issue("reference_conflict"))
        controls = recordControls
        admitted.append(record)
    if group.issues:
        for record in group.records:
            if record.reason is None:
                record.reason = "comparison_evidence_missing"
        return
    if not admitted:
        group.status = "empty"
        group.issues.append(SampleStatisticsIssue("no_eligible_samples"))
        return
    values = [record.value for record in admitted]
    try:
        resultMean = float(mean(values))
        resultSD = stdev(values) if len(values) > 1 else None
        if not _finite(resultMean) or (resultSD is not None and not _finite(resultSD)):
            raise OverflowError("Statistics must be finite.")
    except (OverflowError, ValueError):
        issue = "statistic_overflow"
        group.issues.append(SampleStatisticsIssue(issue))
        for record in admitted:
            record.reason = issue
        return
    group.status = "ready"
    group.n = len(admitted)
    group.mean = resultMean
    group.sd = resultSD
    for record in admitted:
        record.included = True


def sampleStatisticsMethodFingerprint(method) -> str:
    """Identify the ordered operation titles and descriptions of a stored method."""
    payload = [[step.name, step.description] for step in method.operation.steps]
    return sha256(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


class PartSampleStatisticsQuery:
    def __init__(self, config: BaseServiceConfig, limits: SelectionExportLimits | None = None,
                 rule: SampleStatisticsRule | None = None):
        static = config.staticResource
        self.index = RelationshipIndex(static)
        self.parts = ExistingStaticResource(static, "part")
        self.experiments = BaseExperimentRepository(ExistingStaticResource(static, "experiment"))
        self.contexts = BaseContextRepository(ExistingStaticResource(static, "context"))
        self.methods = BaseMethodRepository(ExistingStaticResource(static, "method"))
        self.limits = limits or SelectionExportLimits()
        self.rule = rule

    def version(self, partID: int, experimentID: int) -> str:
        """Confirm direct scope under the current generation without parsing source rows."""
        self._validateIDs(partID, experimentID)
        with partSelectionSnapshot(self.index) as index:
            self._directRecords(index, partID, experimentID, firstOnly=True)
            return index.generation

    def read(self, partID: int, experimentID: int, generation: str) -> PartSampleStatistics:
        self._validateIDs(partID, experimentID)
        if not isinstance(generation, str) or not generation:
            raise ValueError("A dataset generation is required.")
        budget = SelectionReadBudget(self.limits)
        with partSelectionSnapshot(self.index) as index:
            if generation != index.generation:
                raise SampleStatisticsSourceChanged("Dataset generation changed.")
            links = self._directRecords(index, partID, experimentID)
            indexedCount = index.experimentRecordCounts((experimentID,)).get(experimentID, 0)
            if indexedCount > self.limits.maxSourceRecords:
                raise ExportBudgetExceeded("source_records")
            source = self._readSource(experimentID, budget)
            if source is None:
                return PartSampleStatistics(partID, experimentID, None, index.generation, None, None,
                                            [], [SampleStatisticsIssue("source_experiment_unreadable")])
            return self._summarize(partID, experimentID, index.generation, source, links, indexedCount, budget)

    @staticmethod
    def _validateIDs(partID, experimentID) -> None:
        if any(type(ID) is not int or ID <= 0 for ID in (partID, experimentID)):
            raise ValueError("Part and experiment identities must be positive integers.")

    def _directRecords(self, index, partID, experimentID, *, firstOnly=False) -> list[IndexedExperimentRecord]:
        if not self.parts.exists(partID) or not self.experiments.exists(experimentID):
            raise SampleStatisticsScopeUnavailable("Part or experiment is unavailable.")
        try:
            with closing(index.directExperimentRecords(partID, experimentID, self.limits.maxLinks,
                                                       firstOnly=firstOnly)) as records:
                links = list(records)
        except SelectionRootNotFound as error:
            raise SampleStatisticsScopeUnavailable("Part is outside the published scope.") from error
        except SelectionIndexLimitExceeded as error:
            raise ExportBudgetExceeded(str(error)) from error
        if not links:
            raise SampleStatisticsScopeUnavailable("Experiment is not directly linked to the part.")
        return links

    def _readSource(self, experimentID, budget) -> ExperimentSource | None:
        repo = self.experiments
        directory = repo.database.dataDirectory(experimentID)
        try:
            budget.checkFiles(directory, (repo.metaFilename, repo.resultFilename, repo.geneFilename,
                                         repo.environmentFilename, repo.globalEnvironmentFilename,
                                         repo.measureFilename))
            return repo.retrieveSourceByID(experimentID, budget.checkSourceRows)
        except ExportBudgetExceeded:
            raise
        except (*_READ_ERRORS, ExperimentNotFoundException):
            return None

    def _methodFingerprint(self, methodID, budget) -> str | None:
        if methodID is None or not self.methods.exists(methodID):
            return None
        repo = self.methods
        directory = repo.database.dataDirectory(methodID)
        try:
            budget.checkFiles(directory, (repo.metaFilename, repo.operationFilename, repo.referenceFilename))
            return sampleStatisticsMethodFingerprint(repo.retrieveByID(methodID))
        except ExportBudgetExceeded:
            raise
        except (*_READ_ERRORS, MethodNotFoundException):
            return None

    def _context(self, contextID, budget) -> tuple[str | None, str | None]:
        if contextID is None or not self.contexts.exists(contextID):
            return None, None
        repo = self.contexts
        directory = repo.database.dataDirectory(contextID)
        try:
            names = ((repo.metaFilename, repo.unitFilename, repo.referenceFilename)
                     if repo.hasUnitFiles(directory) else (repo.metaFilename,))
            budget.checkFiles(directory, names)
            context = repo.retrieveByID(contextID)
            return context.name, context.host
        except ExportBudgetExceeded:
            raise
        except (*_READ_ERRORS, ContextNotFoundException, ContextTypeUnsupportedException):
            return None, None

    def _summarize(self, partID, experimentID, generation, source, links, indexedCount, budget):
        methodFingerprint = self._methodFingerprint(source.methodID, budget)
        enabled = (source.methodID == 40 and self.rule is not None and methodFingerprint is not None
                   and methodFingerprint == self.rule.methodFingerprint.lower())
        observations, issues, scopedIssues = _collectObservations(partID, source, links, indexedCount, budget, enabled)
        grouped = defaultdict(list)
        for observation in observations:
            grouped[_groupKey(observation)].append(observation)
        groups = []
        contextDetails = {}
        reportedScopes = set()
        for number, observationsInGroup in enumerate(grouped.values(), start=1):
            budget.checkTime()
            item = observationsInGroup[0]
            scope = item.scope
            if scope.contextID not in contextDetails:
                contextDetails[scope.contextID] = self._context(scope.contextID, budget)
            contextName, host = contextDetails[scope.contextID]
            condition = _conditionName(item)
            applicable = enabled and all(row.values.get("DataSource") == _DATA_SOURCE for row in observationsInGroup)
            described = applicable and scope.measurementName == "RPU" and condition == "SD-ALL_40h"
            replicateGroup = item.values.get("BiologicalReplicateGroup")
            records = [row.record for row in observationsInGroup]
            coverageScopes = _coverageScopes(scope, condition)
            reportedScopes.update(coverageScopes)
            relevant = chain(issues, chain.from_iterable(scopedIssues.get(key, ()) for key in coverageScopes),
                             chain.from_iterable(row.issues for row in observationsInGroup))
            budget.checkProjection(256 + 6 * (len(contextName or "") + len(host or "")))
            groupIssues = _projectIssues(budget, relevant)
            projectedCount = len(groupIssues)
            group = SampleStatisticsGroup(
                f"group-{number}", scope.measurementName, scope.sourceUnit, condition, scope.contextID,
                contextName, host, scope.partIDs, item.referenceIDs, item.backgroundIDs,
                replicateGroup if isinstance(replicateGroup, str) else None, item.comparable,
                "SD-All" if described else None, 40 if described else None,
                "records_only", None, None, None, len(records), records, groupIssues,
            )
            _calculate(group, observationsInGroup, applicable, partID)
            for issue in group.issues[projectedCount:]:
                budget.checkProjection(_issueWidth(issue))
            groups.append(group)
        budget.checkTime()
        unassigned = (issue for scope, scoped in scopedIssues.items() if scope not in reportedScopes
                      for issue in scoped)
        resultIssues = _projectIssues(budget, chain(issues, unassigned))
        return PartSampleStatistics(partID, experimentID, source.name, generation, source.methodID,
                                    methodFingerprint, groups, resultIssues)
