"""Eligibility and grouping shared by manual sample inspection and published defaults."""
from collections import Counter, defaultdict
from collections.abc import Iterable
from itertools import chain
from math import isnan
from statistics import mean, stdev

from infrastructure.relationship.PartSelection import IndexedExperimentRecord, positiveID
from infrastructure.relationship.SelectionRead import SelectionReadBudget
from model.experiment.ExperimentSource import ExperimentSourceRecord
from .SampleProfiles import (
    PROFILES_BY_ID, REGISTERED_PROFILES, isFiniteNumber, isKnownText,
    isTechnicalReplicateKey, isUnclaimedQcOrDeviationKey,
    isUnclaimedReplicateVariantKey, keyValue,
    parseSampleIDs, selectProfile,
)
from .SampleTypes import (
    ConditionValue, CoverageScope, ExperimentMetricContext, GroupScope,
    GroupStatus, PartSampleStatistics, PartStrengthCandidate, SampleObservation,
    SampleStatisticsCondition, SampleStatisticsGroup, SampleStatisticsIssue,
    SampleStatisticsRecord,
)


__all__ = [
    "ConditionValue",
    "GroupStatus",
    "PartSampleStatistics",
    "PartStrengthCandidate",
    "SampleStatisticsCondition",
    "SampleStatisticsGroup",
    "SampleStatisticsIssue",
    "SampleStatisticsRecord",
    "summarizeGroups",
]

_MAX_SAFE_INTEGER = 2**53 - 1


def _conditionFields(environment) -> tuple[list[SampleStatisticsCondition], dict[str, SampleStatisticsCondition], set[str]]:
    fields = []
    matching = {}
    conflicts = set()
    for measure in sorted(environment, key=lambda item: (item.name, str(item.value), str(item.unit))):
        value = measure.value.value
        if value == "" and str(measure.unit) == "":
            continue
        if type(value) not in (str, bool, type(None)) and not isFiniteNumber(value):
            value = str(value)
        condition = SampleStatisticsCondition(measure.name, value, str(measure.unit))
        fields.append(condition)
        previous = matching.get(condition.name)
        if previous is not None and (keyValue(previous.value), previous.unit) != (keyValue(value), condition.unit):
            conflicts.add(condition.name)
        matching[condition.name] = condition
    return fields, matching, conflicts


def _buildMetricContext(source, globalFields, budget: SelectionReadBudget) -> ExperimentMetricContext:
    _, globalValues, globalConflicts = globalFields
    globalRoleItem = globalValues.get("MetricRole") if "MetricRole" not in globalConflicts else None
    globalRole = globalRoleItem.value if globalRoleItem is not None else None
    globalRoleUnit = globalRoleItem.unit if globalRoleItem is not None else ""
    allMetrics: set[str] = set()
    strengthRoleMetrics: set[str] = set()
    for row in source.records:
        budget.checkTime()
        if row.unlinkedGene or not row.measurementName:
            continue
        allMetrics.add(row.measurementName)
        localRolePresent = False
        localRoleConflict = False
        localRoleVal = None
        localRoleUnit = ""
        for measure in row.environment or ():
            if measure.name != "MetricRole":
                continue
            val = measure.value.value
            unit = str(measure.unit)
            if val == "" and unit == "":
                continue
            if type(val) not in (str, bool, type(None)) and not isFiniteNumber(val):
                val = str(val)
            if not localRolePresent:
                localRolePresent = True
                localRoleVal, localRoleUnit = val, unit
            elif (keyValue(localRoleVal), localRoleUnit) != (keyValue(val), unit):
                localRoleConflict = True
        if localRolePresent and not localRoleConflict:
            roleValue, roleUnit = localRoleVal, localRoleUnit
        else:
            roleValue, roleUnit = globalRole, globalRoleUnit
        if roleUnit == "" and isinstance(roleValue, str) and roleValue.strip().casefold() == "strength":
            strengthRoleMetrics.add(row.measurementName)
    return ExperimentMetricContext(
        frozenset(allMetrics), frozenset(strengthRoleMetrics), globalRole, globalRoleUnit,
    )


def _observation(
    source: ExperimentSourceRecord, scope: GroupScope, globalFields, localFields=None
) -> tuple[SampleObservation, list[SampleStatisticsIssue], bool]:
    inherited, globalValues, globalConflicts = globalFields
    fields, localValues, localConflicts = (
        localFields if localFields is not None else _conditionFields(source.environment or ())
    )
    values = globalValues | localValues
    conflicts = localConflicts | (globalConflicts - localValues.keys())
    effective = sorted(
        [*fields, *(item for item in inherited if item.name not in localValues)],
        key=lambda item: item.name,
    )
    valuesByName = {name: item.value for name, item in values.items() if name not in conflicts}
    unitsByName = {name: item.unit for name, item in values.items() if name not in conflicts}
    globalValuesByName = {name: item.value for name, item in globalValues.items() if name not in globalConflicts}
    globalUnitsByName = {name: item.unit for name, item in globalValues.items() if name not in globalConflicts}
    profile = selectProfile(valuesByName, unitsByName)
    comparable = tuple(
        item for item in effective
        if item.name not in profile.roleConditions
        and not isTechnicalReplicateKey(item.name)
        and not isUnclaimedQcOrDeviationKey(item.name, profile.roleConditions)
        and not isUnclaimedReplicateVariantKey(item.name, profile.roleConditions)
    )
    value = (None if source.result is None or "source_measure_unverified" in source.issues
             else source.result.value.value)
    precisionLimited = type(value) is int and abs(value) > _MAX_SAFE_INTEGER
    replicate = valuesByName.get("BiologicalReplicate")
    replicateValid = (
        type(replicate) is int and replicate > 0 and unitsByName.get("BiologicalReplicate", "") == ""
    )
    record = SampleStatisticsRecord(
        source.recordID, source.position, source.sampleID,
        value if isFiniteNumber(value) and not precisionLimited else None,
        source.sourceValue, source.sourceUnit,
        effective, replicate if replicateValid else None,
    )
    obsIssues = [SampleStatisticsIssue(code, record.id, record.sourcePosition) for code in source.issues]
    for name in sorted(conflicts):
        obsIssues.append(SampleStatisticsIssue("condition_conflict", record.id, record.sourcePosition, name))
    ambiguousGroup = bool(source.issues or conflicts)
    observation = SampleObservation(
        scope=scope,
        record=record,
        values=valuesByName,
        units=unitsByName,
        globalValues=globalValuesByName,
        globalUnits=globalUnitsByName,
        localKeys=frozenset(localValues.keys()),
        comparable=comparable,
        referenceIDs=parseSampleIDs(valuesByName.get("ReferenceSampleIDs"),
                                    unitsByName.get("ReferenceSampleIDs", "")),
        backgroundIDs=parseSampleIDs(valuesByName.get("BackgroundSampleIDs"),
                                     unitsByName.get("BackgroundSampleIDs", "")),
        precisionLimited=precisionLimited,
        hasIssues=ambiguousGroup,
        profileID=profile.id,
    )
    return observation, obsIssues, ambiguousGroup


def _groupKey(observation: SampleObservation) -> tuple:
    profile = PROFILES_BY_ID[observation.profileID]
    return (
        observation.scope,
        tuple((condition.name, keyValue(condition.value), condition.unit) for condition in observation.comparable),
        profile.groupDiscriminator(observation),
    )


def _scope(source: ExperimentSourceRecord) -> GroupScope | None:
    if source.gene is None:
        return None
    try:
        partIDs = [positiveID(ID) for ID in source.gene.partIDs]
        contextID = positiveID(source.gene.contextID)
    except ValueError:
        return None
    if any(ID is None for ID in partIDs):
        return None
    return GroupScope(contextID, tuple(sorted(partIDs)), source.measurementName, source.sourceUnit)


def _indexedScope(link: IndexedExperimentRecord) -> GroupScope:
    return GroupScope(link.contextID, link.partIDs, link.name, link.unit)


def _coverageScope(
    scope: GroupScope, condition: str | None = None, *,
    verifiedMeasure: bool = True, profileID: str | None = None,
) -> CoverageScope:
    return CoverageScope(
        scope.contextID, scope.partIDs,
        scope.measurementName if verifiedMeasure else None,
        scope.sourceUnit if verifiedMeasure else None,
        condition, profileID,
    )


def _coverageScopes(scope: GroupScope, condition: str | None, profileID: str) -> tuple[CoverageScope, ...]:
    keys = []
    for scopedProfile in (None, profileID):
        keys.extend((
            _coverageScope(scope, profileID=scopedProfile),
            _coverageScope(scope, verifiedMeasure=False, profileID=scopedProfile),
            _coverageScope(scope, condition, profileID=scopedProfile),
            _coverageScope(scope, condition, verifiedMeasure=False, profileID=scopedProfile),
        ))
    return tuple(dict.fromkeys(keys))


def _conditionName(observation: SampleObservation) -> str | None:
    value = observation.values.get("Condition")
    return value if isKnownText(value) else None


def _sameIndexRow(
    source: ExperimentSourceRecord, scope: GroupScope, link: IndexedExperimentRecord,
    methodID: int | None,
) -> bool:
    if source.result is None or source.recordID != link.recordID or methodID != link.methodID:
        return False
    value = source.result.value.value
    if scope != _indexedScope(link) or type(value) is not type(link.value):
        return False
    return value == link.value or (type(value) is float and isnan(value) and isnan(link.value))


def _collectObservations(partID, source, links, expectedRows, budget):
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
        if row.unlinkedGene:
            continue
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
    metricContext = _buildMetricContext(source, globalFields, budget)
    globalWidth = _fieldWidth(globalFields[0])
    observations: list[SampleObservation] = []
    observationIssues: dict[int, list[SampleStatisticsIssue]] = {}
    for row, scope, indexed in selected:
        localFields = _conditionFields(row.environment or ())
        width = _fieldWidth(localFields[0])
        budget.checkProjection(2 * (width + globalWidth) + 256 + 6 * (
            len(row.recordID or "") + len(row.sampleID) + len(row.sourceValue) + len(row.sourceUnit)))
        if row.result is not None and row.result.value.distribution is not None:
            budget.checkProjection(0, len(row.result.value.distribution.values()))
        observation, obsIssues, ambiguousGroup = _observation(row, scope, globalFields, localFields)
        if idCounts[row.recordID] > 1:
            obsIssues.append(observation.issue("record_identity_conflict"))
        conflictingLinks = [link for link in indexed if not _sameIndexRow(row, scope, link, source.methodID)]
        if len(indexed) != 1 or conflictingLinks:
            obsIssues.append(observation.issue("source_index_mismatch"))
            for link in conflictingLinks:
                # The old link carries no condition, so its entire structural scope may be affected.
                scopedIssues[_coverageScope(_indexedScope(link))].append(
                    SampleStatisticsIssue("source_index_mismatch", link.recordID, link.recordIndex))
        if ambiguousGroup:
            condition = None if "source_conditions_unverified" in row.issues else _conditionName(observation)
            key = _coverageScope(scope, condition, verifiedMeasure=(
                "source_measure_unverified" not in row.issues and "record_shape_invalid" not in row.issues))
            scopedIssues[key].extend(obsIssues)
        observations.append(observation)
        observationIssues[observation.record.sourcePosition] = obsIssues

    for profile in REGISTERED_PROFILES:
        for coverageKey, issue in profile.unresolvedComparisonIssues(observations):
            scopedIssues[coverageKey].append(issue)

    budget.checkTime()
    return observations, observationIssues, issues, scopedIssues, metricContext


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


def _calculate(
    group: SampleStatisticsGroup, observations: list[SampleObservation],
    profile, isStrength: bool, strengthReason: str | None,
    partID: int,
) -> None:
    if group.issues:
        group.status = "incomplete"
        for observation in observations:
            observation.record.reason = "coverage_incomplete"
        return
    if not isStrength:
        reason = strengthReason or "measurement_not_supported"
        group.issues.append(SampleStatisticsIssue(reason))
        for observation in observations:
            observation.record.reason = reason
        return
    attributed, attrReason = profile.matchesPartAttribution(partID, observations[0].scope, observations)
    if not attributed:
        reason = attrReason or "combined_parts"
        group.issues.append(SampleStatisticsIssue(reason))
        for observation in observations:
            observation.record.reason = reason
        return

    admittedObs: list[SampleObservation] = []
    for observation in observations:
        reason, unproven = profile.evaluateEligibility(observation)
        if reason is not None:
            observation.record.reason = reason
            if unproven:
                group.issues.append(observation.issue(reason))
            continue
        admittedObs.append(observation)
    for issue in profile.checkGroupConsistency(observations, admittedObs):
        if issue not in group.issues:
            group.issues.append(issue)
    if group.issues:
        for record in group.records:
            if record.reason is None:
                record.reason = "comparison_evidence_missing"
        return
    if not admittedObs:
        group.status = "empty"
        group.issues.append(SampleStatisticsIssue("no_eligible_samples"))
        return
    admitted = [obs.record for obs in admittedObs]
    values = [record.value for record in admitted]
    try:
        resultMean = float(mean(values))
        resultSD = stdev(values) if len(values) > 1 else None
        if not isFiniteNumber(resultMean) or (resultSD is not None and not isFiniteNumber(resultSD)):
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


def summarizeGroups(
    partID, experimentID, generation, source, links, indexedCount, budget,
    methodFingerprint, enabled=True, contextLookup=None,
):
    """
    Summarize directly associated experiment records into verified sample groups.
    The legacy ``enabled`` argument is accepted for call-signature compatibility.
    """
    if contextLookup is None:
        contextLookup = lambda contextID, _budget: (None, None)
    observations, observationIssues, issues, scopedIssues, metricContext = _collectObservations(
        partID, source, links, indexedCount, budget
    )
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
        profile = PROFILES_BY_ID[item.profileID]
        if scope.contextID not in contextDetails:
            contextDetails[scope.contextID] = contextLookup(scope.contextID, budget)
        contextName, host = contextDetails[scope.contextID]
        condition = _conditionName(item)
        isStrength, strengthReason = profile.isStrengthMetric(scope, observationsInGroup, metricContext)
        medium, hours, conflict, interpreted = profile.interpretDisplay(
            scope, isStrength, item.comparable, condition
        )
        replicateGroup, _ = profile.extractReplicateGroup(item)
        records = [row.record for row in observationsInGroup]
        coverageScopes = _coverageScopes(scope, condition, profile.id)
        reportedScopes.update(coverageScopes)
        relevant = chain(
            issues,
            chain.from_iterable(scopedIssues.get(key, ()) for key in coverageScopes),
            chain.from_iterable(observationIssues.get(row.record.sourcePosition, ()) for row in observationsInGroup),
        )
        budget.checkProjection(256 + 6 * (len(contextName or "") + len(host or "")))
        groupIssues = _projectIssues(budget, relevant)
        projectedCount = len(groupIssues)
        group = SampleStatisticsGroup(
            f"group-{number}", scope.measurementName, scope.sourceUnit, condition, scope.contextID,
            contextName, host, scope.partIDs, item.referenceIDs, item.backgroundIDs,
            replicateGroup, list(item.comparable),
            medium, hours, "records_only", None, None, None, len(records), records, groupIssues,
            conflict, interpreted, None,
        )
        _calculate(group, observationsInGroup, profile, isStrength, strengthReason, partID)
        group.ruleProfile = profile.ruleProfileName(observationsInGroup, group.status)
        for issue in group.issues[projectedCount:]:
            budget.checkProjection(_issueWidth(issue))
        groups.append(group)
    budget.checkTime()
    unassigned = (issue for scope, scoped in scopedIssues.items() if scope not in reportedScopes
                  for issue in scoped)
    resultIssues = _projectIssues(budget, chain(issues, unassigned))
    return PartSampleStatistics(
        partID, experimentID, source.name, generation, source.methodID,
        methodFingerprint, groups, resultIssues,
    )
