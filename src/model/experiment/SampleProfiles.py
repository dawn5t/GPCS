"""Pure-function sample statistics contracts and built-in method interpretation profiles."""
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from math import isclose, isfinite
import re
from typing import Protocol

from .SampleTypes import (
    ConditionValue, CoverageScope, ExperimentMetricContext, GroupScope,
    SampleObservation, SampleStatisticsCondition, SampleStatisticsIssue,
)


SAMPLE_STATISTICS_RULE_VERSION = "gpcs-sample-v2"
GENERIC_CONTRACT_VERSION = "gpcs-sample-v1"
LIST_SEPARATOR = ";"

FLOWQC_DATA_SOURCE = "FlowQC_RPU processed workbooks"
_FLOWQC_REPLICATE_TYPE = "independent colonies; biological replicates"
_FLOWQC_MEDIA = {
    "SD-ALL": "SD-All",
    "SC-Gal": "SC-Gal",
    "SD>SC-Gal": "SD-All → SC-Gal",
    "SC-Eth/Glu 0.2%": "SC-Eth/Glu 0.2%",
    "SC-Eth/Glu 1%": "SC-Eth/Glu 1%",
    "SC-Gly/Glu 0.05%": "SC-Gly/Glu 0.05%",
    "SC-Gly/Glu 1%": "SC-Gly/Glu 1%",
    "SC-Gly/Glu1%": "SC-Gly/Glu 1%",
}
_FLOWQC_ROLE_CONDITIONS = frozenset({
    "BackgroundConstruct", "BackgroundMedian", "BackgroundNReleased", "BackgroundSampleIDs",
    "BiologicalReplicate", "BiologicalReplicateGroup", "NearOrBelowBackground", "NoiseModelOutlier",
    "NormalizationScope", "NormalizationStatus", "PartName", "PartType", "QCStatus",
    "ReferenceConstruct", "ReferenceMedian", "ReferenceMinusBackground", "ReferenceNReleased",
    "ReferenceSampleIDs", "ReplicateType", "SampleStatisticsContract",
})

CONTROL_PROOF_KEYS = frozenset({
    "ReferenceSampleIDs", "BackgroundSampleIDs",
    "ReferenceMedian", "BackgroundMedian", "ReferenceMinusBackground",
    "ReferenceNReleased", "BackgroundNReleased",
})
GENERIC_ROLE_CONDITIONS = frozenset({
    "SampleStatisticsContract", "ReplicateBasis", "ReplicateType",
    "BiologicalReplicate", "ReplicateGroup", "BiologicalReplicateGroup",
    "SampleQC", "QCReason", "StrengthMetrics", "MetricRole", "TargetPartID",
    "NormalizationStatus", "NormalizationScope",
    *CONTROL_PROOF_KEYS,
})
_GENERIC_ACTIVATION_KEYS = frozenset({
    "ReplicateBasis", "ReplicateType", "SampleStatisticsContract",
})
_GENERIC_EXPLICIT_DECLARATION_KEYS = frozenset({
    "SampleStatisticsContract", "ReplicateBasis", "ReplicateType", "SampleQC",
})
DEFAULT_STRENGTH_METRICS = frozenset({"RPU", "RRU", "RTU"})
GENERIC_STRENGTH_NAME_ALIASES: tuple[str, ...] = ("Strength", "strength")
METRIC_ROLE_VALUES: tuple[str, ...] = ("strength", "raw", "auxiliary")
REPLICATE_BASIS_READY = "biological"
_BIOLOGICAL_REPLICATE_TYPES = frozenset({
    "independent colonies; biological replicates",
    "independent_biological_replicates",
    REPLICATE_BASIS_READY,
})
TECHNICAL_REPLICATE_BASES = frozenset({
    "technical", "parallel_wells", "repeated_sampling",
})
SAMPLE_QC_READY = "pass"
SAMPLE_QC_EXCLUDED_VALUES: tuple[str, ...] = ("exclude", "fail")
SAMPLE_QC_EXCLUDE_PREFIX = "exclude:"
NORMALIZATION_STATUS_READY = "COMPUTED"
TECHNICAL_REPLICATE_REQUIRED_TOKEN = "technical"
TECHNICAL_REPLICATE_COMPANION_TOKENS = frozenset({
    "replicate", "replicates", "repeat", "repeats",
    "injection", "injections", "well", "wells",
})
TECHNICAL_REPLICATE_JOINED = frozenset({
    "technical_replicate", "technical_replicates",
    "technical_repeat", "technical_repeats",
    "tech_rep", "tech_reps",
    "technical_injection", "technical_injections",
    "techrep", "techreps",
    "technicalreplicate", "technicalreplicates",
    "technicalrepeat", "technicalrepeats",
    "technicalinjection", "technicalinjections",
})
UNCLAIMED_QC_TOKENS = frozenset({"qc", "outlier"})
UNCLAIMED_QC_JOINED = frozenset({
    "data_use_status", "protocol_deviation", "protocol_status",
    "excluded_clone", "negative_control_excluded",
    "rpu_status", "cross_time_interpretation", "near_or_below_background",
    "qcstatus", "qcnote", "qcflag", "qcflags", "sampleqc", "qcreason",
})
UNCLAIMED_REPLICATE_VARIANT_JOINED = frozenset({"replicate_basis", "replicate_type"})
_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_TOKEN_SEPARATOR = re.compile(r"[^A-Za-z0-9]+")
_TIME_UNITS = frozenset({"h", "hr", "hours"})
_MAX_CULTURE_HOURS = 1_000_000


def isNonEmptyValue(value: object) -> bool:
    return value is not None and not (isinstance(value, str) and not value.strip())


def isLiteralNone(value: object) -> bool:
    return isinstance(value, str) and value.strip().casefold() == "none"


def isKnownText(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not isLiteralNone(value)


def isFiniteNumber(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return isfinite(value)
    except OverflowError:
        return False


def keyValue(value: ConditionValue) -> tuple[str, ConditionValue]:
    return type(value).__name__, value


def parseSampleIDs(value: ConditionValue, unit: str = "") -> tuple[str, ...]:
    if unit != "" or not isinstance(value, str) or not value.strip() or isLiteralNone(value):
        return ()
    samples = [item.strip() for item in value.split(LIST_SEPARATOR)]
    if "" in samples or any(isLiteralNone(item) for item in samples) or len(set(samples)) != len(samples):
        return ()
    return tuple(sorted(samples))


def tokenizeFieldName(name: str) -> tuple[str, ...]:
    splitCamel = _CAMEL_BOUNDARY.sub("_", name)
    return tuple(part.lower() for part in _TOKEN_SEPARATOR.split(splitCamel) if part)


def isTechnicalReplicateKey(name: str) -> bool:
    tokens = tokenizeFieldName(name)
    if not tokens:
        return False
    joined = "_".join(tokens)
    if joined in TECHNICAL_REPLICATE_JOINED:
        return True
    return TECHNICAL_REPLICATE_REQUIRED_TOKEN in tokens and any(
        token in TECHNICAL_REPLICATE_COMPANION_TOKENS
        for token in tokens
    )


def isUnclaimedQcOrDeviationKey(name: str, roleConditions: frozenset[str]) -> bool:
    if name in roleConditions:
        return False
    tokens = tokenizeFieldName(name)
    if not tokens:
        return False
    joined = "_".join(tokens)
    if joined in UNCLAIMED_QC_JOINED:
        return True
    return any(token in UNCLAIMED_QC_TOKENS for token in tokens)


def isUnclaimedReplicateVariantKey(name: str, roleConditions: frozenset[str]) -> bool:
    if name in roleConditions:
        return False
    return "_".join(tokenizeFieldName(name)) in UNCLAIMED_REPLICATE_VARIANT_JOINED


def _hasEmptyUnit(units: Mapping[str, str], name: str) -> bool:
    return units.get(name, "") == ""


def _contractVersionIssue(observation: SampleObservation) -> tuple[str | None, bool]:
    if "SampleStatisticsContract" not in observation.values:
        return None, False
    value = observation.values["SampleStatisticsContract"]
    if not _hasEmptyUnit(observation.units, "SampleStatisticsContract") or value != GENERIC_CONTRACT_VERSION:
        return "contract_version_unsupported", True
    return None, False


def _technicalReplicateObsIssue(observation: SampleObservation) -> tuple[str | None, bool]:
    for name, value in observation.values.items():
        if not isTechnicalReplicateKey(name) or not isNonEmptyValue(value):
            continue
        if not _hasEmptyUnit(observation.units, name) or type(value) is not int or value != 1:
            return "technical_replicates_unsupported", True
    return None, False


def _technicalReplicateGroupIssues(observations: Sequence[SampleObservation]) -> list[SampleStatisticsIssue]:
    issues: list[SampleStatisticsIssue] = []
    valuesByKey: dict[str, set[tuple[str, ConditionValue, str]]] = defaultdict(set)
    for observation in observations:
        for name, value in observation.values.items():
            if not isTechnicalReplicateKey(name) or not isNonEmptyValue(value):
                continue
            unit = observation.units.get(name, "")
            valuesByKey[name].add((*keyValue(value), unit))
            if unit != "" or type(value) is not int or value != 1:
                issues.append(observation.issue("technical_replicates_unsupported", name))
    for name, distinct in valuesByKey.items():
        if len(distinct) > 1 and not issues:
            issues.append(observations[0].issue("technical_replicates_unsupported", name))
    return issues


def _unclaimedQcObsIssue(observation: SampleObservation, roleConditions: frozenset[str]) -> tuple[str | None, bool]:
    for name, value in observation.values.items():
        if isUnclaimedQcOrDeviationKey(name, roleConditions) and isNonEmptyValue(value):
            return "qc_unverified", True
    return None, False


def _unclaimedReplicateVariantObsIssue(
    observation: SampleObservation, roleConditions: frozenset[str]
) -> tuple[str | None, bool]:
    for name, value in observation.values.items():
        if isUnclaimedReplicateVariantKey(name, roleConditions) and isNonEmptyValue(value):
            return "independent_replicates_unverified", True
    return None, False


def _controlValues(observation: SampleObservation) -> tuple[int | float, ...] | None:
    values = observation.values
    units = observation.units
    for key in CONTROL_PROOF_KEYS:
        if key in values and not _hasEmptyUnit(units, key):
            return None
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
    if not all(isFiniteNumber(value) for value in (ref, back, delta)) or delta <= 0:
        return None
    if not isclose(ref - back, delta, rel_tol=1e-12):
        return None
    return ref, back, delta


def _parseCultureHours(value: ConditionValue, unit: str) -> int | None:
    if unit not in _TIME_UNITS:
        return None
    if type(value) is int and 0 <= value <= _MAX_CULTURE_HOURS:
        return value
    if type(value) is float and isFiniteNumber(value) and 0 <= value <= _MAX_CULTURE_HOURS and value.is_integer():
        return int(value)
    return None


def _extractStructuredDisplay(
    comparable: Sequence[SampleStatisticsCondition],
) -> tuple[str | None, int | None, bool]:
    media: list[str] = []
    hoursList: list[int] = []
    for field in comparable:
        lower = field.name.casefold()
        if lower == "medium" and isKnownText(field.value):
            media.append(field.value)
        if lower == "time":
            parsed = _parseCultureHours(field.value, field.unit)
            if parsed is not None:
                hoursList.append(parsed)
    medium = media[0] if media else None
    hours = hoursList[0] if hoursList else None
    mediumConflict = len({item.casefold() for item in media}) > 1
    hoursConflict = len(set(hoursList)) > 1
    return medium, hours, mediumConflict or hoursConflict


def _conditionName(observation: SampleObservation) -> str | None:
    value = observation.values.get("Condition")
    return value if isKnownText(value) else None


def _hasFlowqcComparableCondition(observation: SampleObservation) -> bool:
    if isKnownText(_conditionName(observation)):
        return True
    media = {field.value.casefold() for field in observation.comparable
             if field.name.casefold() == "medium" and isKnownText(field.value)}
    times = {_parseCultureHours(field.value, field.unit) for field in observation.comparable
             if field.name.casefold() == "time"}
    times.discard(None)
    return len(media) == 1 and len(times) == 1


class SampleProfile(Protocol):
    id: str
    activationKeys: frozenset[str]
    roleConditions: frozenset[str]

    def matchesObservation(
        self, values: Mapping[str, ConditionValue], units: Mapping[str, str]
    ) -> bool: ...

    def extractReplicateGroup(self, observation: SampleObservation) -> tuple[str | None, bool]: ...

    def groupDiscriminator(self, observation: SampleObservation) -> tuple: ...

    def isStrengthMetric(
        self, scope: GroupScope, observations: Sequence[SampleObservation],
        metricContext: ExperimentMetricContext,
    ) -> tuple[bool, str | None]: ...

    def matchesPartAttribution(
        self, partID: int, scope: GroupScope, observations: Sequence[SampleObservation]
    ) -> tuple[bool, str | None]: ...

    def evaluateEligibility(self, observation: SampleObservation) -> tuple[str | None, bool]: ...

    def checkGroupConsistency(
        self, observations: Sequence[SampleObservation], admitted: Sequence[SampleObservation]
    ) -> list[SampleStatisticsIssue]: ...

    def interpretDisplay(
        self, scope: GroupScope, isStrength: bool,
        comparable: Sequence[SampleStatisticsCondition], condition: str | None
    ) -> tuple[str | None, int | None, bool, bool]: ...

    def unresolvedComparisonIssues(
        self, observations: Sequence[SampleObservation]
    ) -> list[tuple[CoverageScope, SampleStatisticsIssue]]: ...

    def ruleProfileName(
        self, observations: Sequence[SampleObservation], status: str
    ) -> str | None: ...


class FlowQCRpuProfile:
    """Method-agnostic interpretation profile for FlowQC_RPU processed workbooks."""

    id: str = "flowqc-rpu-v1"
    activationKeys: frozenset[str] = frozenset({"DataSource"})
    roleConditions: frozenset[str] = _FLOWQC_ROLE_CONDITIONS

    def matchesObservation(
        self, values: Mapping[str, ConditionValue], units: Mapping[str, str]
    ) -> bool:
        return values.get("DataSource") == FLOWQC_DATA_SOURCE and _hasEmptyUnit(units, "DataSource")

    def extractReplicateGroup(self, observation: SampleObservation) -> tuple[str | None, bool]:
        if "BiologicalReplicateGroup" not in observation.values:
            return None, True
        value = observation.values["BiologicalReplicateGroup"]
        if _hasEmptyUnit(observation.units, "BiologicalReplicateGroup") and isKnownText(value):
            return value, True
        return None, False

    def groupDiscriminator(self, observation: SampleObservation) -> tuple:
        values = observation.values
        return (
            self.id,
            observation.referenceIDs,
            observation.backgroundIDs,
            keyValue(values.get("NormalizationScope")),
            keyValue(values.get("BiologicalReplicateGroup")),
        )

    def isStrengthMetric(
        self, scope: GroupScope, observations: Sequence[SampleObservation],
        metricContext: ExperimentMetricContext,
    ) -> tuple[bool, str | None]:
        if scope.measurementName == "RPU":
            return True, None
        return False, "measurement_not_supported"

    def matchesPartAttribution(
        self, partID: int, scope: GroupScope, observations: Sequence[SampleObservation]
    ) -> tuple[bool, str | None]:
        if scope.partIDs == (partID,):
            return True, None
        return False, "combined_parts"

    def evaluateEligibility(self, observation: SampleObservation) -> tuple[str | None, bool]:
        reason, unproven = _contractVersionIssue(observation)
        if reason is not None:
            return reason, unproven
        reason, unproven = _technicalReplicateObsIssue(observation)
        if reason is not None:
            return reason, unproven
        reason, unproven = _unclaimedQcObsIssue(observation, self.roleConditions)
        if reason is not None:
            return reason, unproven
        reason, unproven = _unclaimedReplicateVariantObsIssue(observation, self.roleConditions)
        if reason is not None:
            return reason, unproven

        values = observation.values
        units = observation.units
        qc = values.get("QCStatus")
        if not isKnownText(qc) or not _hasEmptyUnit(units, "QCStatus"):
            return "qc_unverified", True
        if qc != "RELEASED_FOR_QUANTITATIVE_ANALYSIS":
            return "qc_not_released", False
        normalization = values.get("NormalizationStatus")
        if not isKnownText(normalization) or not _hasEmptyUnit(units, "NormalizationStatus"):
            return "normalization_unverified", True
        if normalization != NORMALIZATION_STATUS_READY:
            return "normalization_not_computed", False
        if observation.record.value is None and not observation.precisionLimited:
            return "invalid_value", False
        if (_controlValues(observation) is None
                or not _hasEmptyUnit(units, "NormalizationScope")
                or not isKnownText(values.get("NormalizationScope"))
                or not _hasEmptyUnit(units, "BiologicalReplicateGroup")
                or not isKnownText(values.get("BiologicalReplicateGroup"))
                or not _hasFlowqcComparableCondition(observation)
                or observation.scope.contextID is None):
            return "comparison_evidence_missing", True
        if (not _hasEmptyUnit(units, "ReplicateType")
                or values.get("ReplicateType") != _FLOWQC_REPLICATE_TYPE
                or not _hasEmptyUnit(units, "BiologicalReplicate")
                or not isKnownText(observation.record.sampleID)
                or observation.record.replicate is None):
            return "independent_replicates_unverified", True
        if observation.precisionLimited:
            return "numeric_precision_unsupported", True
        return None, False

    def checkGroupConsistency(
        self, observations: Sequence[SampleObservation], admitted: Sequence[SampleObservation]
    ) -> list[SampleStatisticsIssue]:
        issues = _technicalReplicateGroupIssues(observations)
        for observation in observations:
            if _classifyReplicateBasis(observation) == "technical":
                issues.append(observation.issue("technical_replicates_unsupported"))
            variantReason, _ = _unclaimedReplicateVariantObsIssue(observation, self.roleConditions)
            if variantReason is not None:
                issues.append(observation.issue(variantReason))
        samples: set[str] = set()
        replicates: set[int] = set()
        for observation in observations:
            record = observation.record
            normalizedSample = record.sampleID.strip() if isinstance(record.sampleID, str) else ""
            if (normalizedSample and normalizedSample in samples) or (
                record.replicate is not None and record.replicate in replicates
            ):
                issues.append(observation.issue("independent_replicates_unverified"))
            if normalizedSample:
                samples.add(normalizedSample)
            if record.replicate is not None:
                replicates.add(record.replicate)
        controls = None
        for observation in admitted:
            recordControls = _controlValues(observation)
            if controls is not None and controls != recordControls:
                issues.append(observation.issue("reference_conflict"))
            controls = recordControls
        return issues

    def interpretDisplay(
        self, scope: GroupScope, isStrength: bool,
        comparable: Sequence[SampleStatisticsCondition], condition: str | None
    ) -> tuple[str | None, int | None, bool, bool]:
        medium, hours, structuredConflict = _extractStructuredDisplay(comparable)
        if not isStrength or not condition:
            return medium, hours, structuredConflict, False
        label, separator, duration = condition.rpartition("_")
        digits = duration.removesuffix("h")
        if not (separator and label in _FLOWQC_MEDIA and duration.endswith("h")
                and len(digits) <= 6 and digits.isascii() and digits.isdigit()):
            return medium, hours, structuredConflict, False
        labelMedium = _FLOWQC_MEDIA[label]
        labelHours = int(digits)
        if ((medium is not None and medium.casefold() != labelMedium.casefold())
                or (hours is not None and hours != labelHours)):
            return medium, hours, True, True
        return medium or labelMedium, labelHours if hours is None else hours, structuredConflict, True

    def unresolvedComparisonIssues(
        self, observations: Sequence[SampleObservation]
    ) -> list[tuple[CoverageScope, SampleStatisticsIssue]]:
        if not any(obs.profileID == self.id for obs in observations):
            return []
        result: list[tuple[CoverageScope, SampleStatisticsIssue]] = []
        for observation in observations:
            scope = observation.scope
            if scope.measurementName != "RPU" or len(scope.partIDs) != 1:
                continue
            origin = observation.values.get("DataSource")
            originUnit = observation.units.get("DataSource", "")
            if not isKnownText(origin):
                if not observation.hasIssues:
                    key = CoverageScope(scope.contextID, scope.partIDs, scope.measurementName,
                                        scope.sourceUnit, _conditionName(observation), profileID=None)
                    result.append((key, observation.issue("source_origin_unverified")))
                continue
            if origin != FLOWQC_DATA_SOURCE or originUnit != "":
                continue
            _, unproven = self.evaluateEligibility(observation)
            if not unproven:
                continue
            if (not observation.referenceIDs or not observation.backgroundIDs
                    or not isKnownText(observation.values.get("BiologicalReplicateGroup"))
                    or not isKnownText(observation.values.get("NormalizationScope"))
                    or not _hasFlowqcComparableCondition(observation)):
                key = CoverageScope(scope.contextID, scope.partIDs, scope.measurementName,
                                    scope.sourceUnit, _conditionName(observation), profileID=self.id)
                result.append((key, observation.issue("comparison_evidence_missing")))
        return result

    def ruleProfileName(
        self, observations: Sequence[SampleObservation], status: str
    ) -> str | None:
        return self.id


def _parseStrengthMetrics(value: ConditionValue, unit: str) -> frozenset[str] | None:
    if unit != "" or not isinstance(value, str) or not value.strip() or isLiteralNone(value):
        return None
    items = [item.strip() for item in value.split(LIST_SEPARATOR)]
    if not items or "" in items or any(isLiteralNone(item) for item in items) or len(set(items)) != len(items):
        return None
    return frozenset(items)


def _parseMetricRole(value: ConditionValue, unit: str) -> str | None:
    if unit != "" or not isKnownText(value):
        return None
    role = value.strip().casefold()
    return role if role in METRIC_ROLE_VALUES else None


def _parseTargetPartID(observation: SampleObservation) -> tuple[bool, int | None, bool]:
    """Return (present, targetID, valid) for TargetPartID."""
    if "TargetPartID" not in observation.values:
        return False, None, True
    value = observation.values["TargetPartID"]
    unit = observation.units.get("TargetPartID", "")
    if unit != "" or type(value) is not int or value <= 0 or value not in observation.scope.partIDs:
        return True, None, False
    return True, value, True


def _classifyReplicateBasis(observation: SampleObservation) -> str:
    values = observation.values
    units = observation.units
    basisKind: str | None = None
    typeKind: str | None = None

    if "ReplicateBasis" in values:
        raw = values["ReplicateBasis"]
        if not _hasEmptyUnit(units, "ReplicateBasis") or not isKnownText(raw):
            basisKind = "invalid"
        else:
            lower = raw.strip().casefold()
            if lower == REPLICATE_BASIS_READY:
                basisKind = REPLICATE_BASIS_READY
            elif lower in TECHNICAL_REPLICATE_BASES:
                basisKind = "technical"
            else:
                basisKind = "invalid"

    if "ReplicateType" in values:
        raw = values["ReplicateType"]
        if not _hasEmptyUnit(units, "ReplicateType") or not isKnownText(raw):
            typeKind = "invalid"
        else:
            lower = raw.strip().casefold()
            if lower in _BIOLOGICAL_REPLICATE_TYPES:
                typeKind = "biological"
            elif any(word in lower for word in ("technical", "parallel", "repeated")):
                typeKind = "technical"
            else:
                typeKind = "invalid"

    if basisKind is None and typeKind is None:
        return "missing"
    if basisKind is not None and typeKind is not None:
        if basisKind == typeKind:
            return basisKind
        return "invalid"
    return basisKind or typeKind or "missing"


def _evaluateSampleQC(observation: SampleObservation) -> tuple[str | None, bool]:
    values = observation.values
    units = observation.units
    if "SampleQC" not in values:
        return "qc_unverified", True
    raw = values["SampleQC"]
    if not _hasEmptyUnit(units, "SampleQC") or not isKnownText(raw):
        return "qc_unverified", True
    stripped = raw.strip()
    lower = stripped.casefold()
    hasReason = "QCReason" in values and isNonEmptyValue(values["QCReason"])
    if hasReason and (not _hasEmptyUnit(units, "QCReason") or not isKnownText(values["QCReason"])):
        return "qc_unverified", True
    if lower == SAMPLE_QC_READY:
        if hasReason:
            return "qc_unverified", True
        return None, False
    if lower in SAMPLE_QC_EXCLUDED_VALUES:
        return "qc_excluded", False
    if lower.startswith(SAMPLE_QC_EXCLUDE_PREFIX):
        suffix = stripped[len(SAMPLE_QC_EXCLUDE_PREFIX):].strip()
        if not suffix or isLiteralNone(suffix):
            return "qc_unverified", True
        return "qc_excluded", False
    return "qc_unverified", True


class GenericSampleContract:
    """Core self-describing sample statistics contract (gpcs-sample-v1)."""

    id: str = GENERIC_CONTRACT_VERSION
    activationKeys: frozenset[str] = _GENERIC_ACTIVATION_KEYS
    roleConditions: frozenset[str] = GENERIC_ROLE_CONDITIONS

    def matchesObservation(
        self, values: Mapping[str, ConditionValue], units: Mapping[str, str]
    ) -> bool:
        return True

    def extractReplicateGroup(self, observation: SampleObservation) -> tuple[str | None, bool]:
        values = observation.values
        units = observation.units
        hasPrimary = "ReplicateGroup" in values
        hasAlias = "BiologicalReplicateGroup" in values
        if not hasPrimary and not hasAlias:
            return None, True
        resolved: list[str] = []
        for name, present in (("ReplicateGroup", hasPrimary), ("BiologicalReplicateGroup", hasAlias)):
            if not present:
                continue
            value = values[name]
            if not _hasEmptyUnit(units, name) or not isKnownText(value):
                return None, False
            resolved.append(value)
        if len(set(resolved)) > 1:
            return None, False
        return resolved[0], True

    def groupDiscriminator(self, observation: SampleObservation) -> tuple:
        replicateGroup, replicateValid = self.extractReplicateGroup(observation)
        return (
            self.id,
            "TargetPartID" in observation.values,
            keyValue(observation.values.get("TargetPartID")),
            observation.units.get("TargetPartID", ""),
            replicateGroup if replicateValid else ("__invalid_replicate_group__",
                                                   keyValue(observation.values.get("ReplicateGroup")),
                                                   keyValue(observation.values.get("BiologicalReplicateGroup"))),
            "NormalizationScope" in observation.values,
            keyValue(observation.values.get("NormalizationScope")),
            observation.units.get("NormalizationScope", ""),
            observation.referenceIDs,
            observation.backgroundIDs,
        )

    def isStrengthMetric(
        self, scope: GroupScope, observations: Sequence[SampleObservation],
        metricContext: ExperimentMetricContext,
    ) -> tuple[bool, str | None]:
        roleSpecs: set[tuple[bool, tuple[str, ConditionValue] | None, str]] = set()
        metricsSpecs: set[tuple[bool, tuple[str, ConditionValue] | None, str]] = set()
        for obs in observations:
            if "StrengthMetrics" in obs.localKeys:
                if ("StrengthMetrics" not in obs.globalValues
                        or keyValue(obs.values.get("StrengthMetrics")) != keyValue(obs.globalValues.get("StrengthMetrics"))
                        or obs.units.get("StrengthMetrics", "") != obs.globalUnits.get("StrengthMetrics", "")):
                    return False, "comparison_evidence_missing"
            rolePresent = "MetricRole" in obs.values
            roleSpecs.add((rolePresent, keyValue(obs.values["MetricRole"]) if rolePresent else None,
                           obs.units.get("MetricRole", "")))
            metricsPresent = "StrengthMetrics" in obs.values
            metricsSpecs.add((metricsPresent, keyValue(obs.values["StrengthMetrics"]) if metricsPresent else None,
                              obs.units.get("StrengthMetrics", "")))
        if len(roleSpecs) > 1 or len(metricsSpecs) > 1:
            return False, "comparison_evidence_missing"

        first = observations[0]
        hasRole = "MetricRole" in first.values
        hasMetrics = "StrengthMetrics" in first.values
        parsedRole = None
        parsedMetrics = None
        if hasRole:
            parsedRole = _parseMetricRole(first.values["MetricRole"], first.units.get("MetricRole", ""))
            if parsedRole is None:
                return False, "comparison_evidence_missing"
        if hasMetrics:
            parsedMetrics = _parseStrengthMetrics(first.values["StrengthMetrics"], first.units.get("StrengthMetrics", ""))
            if parsedMetrics is None:
                return False, "comparison_evidence_missing"

        if parsedRole is not None and parsedMetrics is not None:
            inMetrics = scope.measurementName in parsedMetrics
            if inMetrics != (parsedRole == "strength"):
                return False, "comparison_evidence_missing"

        if parsedRole is not None:
            if parsedRole in ("raw", "auxiliary"):
                return False, "measurement_not_supported"
            if parsedMetrics is None and len(metricContext.allMetrics) > 1:
                globalIsStrength = (
                    metricContext.globalMetricRoleUnit == ""
                    and isinstance(metricContext.globalMetricRole, str)
                    and metricContext.globalMetricRole.strip().casefold() == "strength"
                )
                if globalIsStrength or not (metricContext.strengthRoleMetrics < metricContext.allMetrics):
                    return False, "comparison_evidence_missing"
            return True, None

        if parsedMetrics is not None:
            if scope.measurementName in parsedMetrics:
                return True, None
            return False, "measurement_not_supported"

        if scope.measurementName in DEFAULT_STRENGTH_METRICS and scope.sourceUnit in ("", scope.measurementName):
            return True, None
        if scope.measurementName in GENERIC_STRENGTH_NAME_ALIASES and scope.sourceUnit in DEFAULT_STRENGTH_METRICS:
            return True, None
        return False, "measurement_not_supported"

    def matchesPartAttribution(
        self, partID: int, scope: GroupScope, observations: Sequence[SampleObservation]
    ) -> tuple[bool, str | None]:
        present, targetID, valid = _parseTargetPartID(observations[0])
        if not present:
            if scope.partIDs == (partID,):
                return True, None
            return False, "combined_parts"
        if not valid:
            return False, "comparison_evidence_missing"
        if targetID == partID:
            return True, None
        return False, "combined_parts"

    def evaluateEligibility(self, observation: SampleObservation) -> tuple[str | None, bool]:
        reason, unproven = _contractVersionIssue(observation)
        if reason is not None:
            return reason, unproven
        reason, unproven = _unclaimedQcObsIssue(observation, self.roleConditions)
        if reason is not None:
            return reason, unproven
        reason, unproven = _unclaimedReplicateVariantObsIssue(observation, self.roleConditions)
        if reason is not None:
            return reason, unproven
        reason, unproven = _evaluateSampleQC(observation)
        if reason is not None:
            return reason, unproven

        values = observation.values
        units = observation.units
        if "NormalizationStatus" in values:
            norm = values["NormalizationStatus"]
            if not _hasEmptyUnit(units, "NormalizationStatus") or not isKnownText(norm):
                return "normalization_unverified", True
            if norm != NORMALIZATION_STATUS_READY:
                return "normalization_not_computed", False

        if observation.record.value is None and not observation.precisionLimited:
            return "invalid_value", False

        _, repGroupValid = self.extractReplicateGroup(observation)
        hasComparable = any(isNonEmptyValue(item.value) for item in observation.comparable)
        normScopeValid = (
            "NormalizationScope" not in values
            or (_hasEmptyUnit(units, "NormalizationScope") and isKnownText(values["NormalizationScope"]))
        )
        hasControlKey = any(key in values for key in CONTROL_PROOF_KEYS)
        controlValid = not hasControlKey or _controlValues(observation) is not None
        if (observation.scope.contextID is None or not hasComparable or not repGroupValid
                or not normScopeValid or not controlValid):
            return "comparison_evidence_missing", True

        reason, unproven = _technicalReplicateObsIssue(observation)
        if reason is not None:
            return reason, unproven
        basis = _classifyReplicateBasis(observation)
        if basis == "technical":
            return "technical_replicates_unsupported", True
        if basis != "biological":
            return "independent_replicates_unverified", True
        sampleValid = isinstance(observation.record.sampleID, str) and bool(observation.record.sampleID.strip())
        if not sampleValid or observation.record.replicate is None or not _hasEmptyUnit(units, "BiologicalReplicate"):
            return "independent_replicates_unverified", True

        if observation.precisionLimited:
            return "numeric_precision_unsupported", True
        return None, False

    def checkGroupConsistency(
        self, observations: Sequence[SampleObservation], admitted: Sequence[SampleObservation]
    ) -> list[SampleStatisticsIssue]:
        issues = _technicalReplicateGroupIssues(observations)
        for observation in observations:
            if _classifyReplicateBasis(observation) == "technical":
                issues.append(observation.issue("technical_replicates_unsupported"))
            variantReason, _ = _unclaimedReplicateVariantObsIssue(observation, self.roleConditions)
            if variantReason is not None:
                issues.append(observation.issue(variantReason))
        samples: set[str] = set()
        replicates: set[int] = set()
        for observation in observations:
            record = observation.record
            normalizedSample = record.sampleID.strip() if isinstance(record.sampleID, str) else ""
            if not normalizedSample:
                issues.append(observation.issue("independent_replicates_unverified"))
            elif normalizedSample in samples:
                issues.append(observation.issue("independent_replicates_unverified"))
            else:
                samples.add(normalizedSample)
            if "BiologicalReplicate" in observation.values and record.replicate is None:
                issues.append(observation.issue("independent_replicates_unverified"))
            elif record.replicate is not None:
                if record.replicate in replicates:
                    issues.append(observation.issue("independent_replicates_unverified"))
                else:
                    replicates.add(record.replicate)

        controls = None
        hasAnyControl = any(
            any(key in obs.values for key in CONTROL_PROOF_KEYS)
            for obs in admitted
        )
        if hasAnyControl:
            for observation in admitted:
                recordControls = _controlValues(observation)
                if recordControls is None:
                    issues.append(observation.issue("comparison_evidence_missing"))
                elif controls is not None and controls != recordControls:
                    issues.append(observation.issue("reference_conflict"))
                else:
                    controls = recordControls
        return issues

    def interpretDisplay(
        self, scope: GroupScope, isStrength: bool,
        comparable: Sequence[SampleStatisticsCondition], condition: str | None
    ) -> tuple[str | None, int | None, bool, bool]:
        medium, hours, conflict = _extractStructuredDisplay(comparable)
        return medium, hours, conflict, False

    _SCOPE_CHECKS: tuple[
        tuple[
            str,
            Callable[["GenericSampleContract", SampleObservation], bool],
            Callable[["GenericSampleContract", SampleObservation], bool],
        ],
        ...,
    ] = (
        ("ReplicateGroup",
         lambda _contract, o: "ReplicateGroup" in o.values or "BiologicalReplicateGroup" in o.values,
         lambda contract, o: contract.extractReplicateGroup(o)[1]),
        ("NormalizationScope",
         lambda _contract, o: "NormalizationScope" in o.values,
         lambda _contract, o: _hasEmptyUnit(o.units, "NormalizationScope") and isKnownText(o.values["NormalizationScope"])),
        ("ReferenceSampleIDs",
         lambda _contract, o: "ReferenceSampleIDs" in o.values,
         lambda _contract, o: bool(o.referenceIDs)),
        ("BackgroundSampleIDs",
         lambda _contract, o: "BackgroundSampleIDs" in o.values,
         lambda _contract, o: bool(o.backgroundIDs)),
    )

    def unresolvedComparisonIssues(
        self, observations: Sequence[SampleObservation]
    ) -> list[tuple[CoverageScope, SampleStatisticsIssue]]:
        byScope: dict[GroupScope, list[SampleObservation]] = defaultdict(list)
        for obs in observations:
            if obs.profileID == self.id:
                byScope[obs.scope].append(obs)
        result: list[tuple[CoverageScope, SampleStatisticsIssue]] = []
        for scope, bucket in byScope.items():
            hasDeclaration = any(
                key in obs.values and isNonEmptyValue(obs.values[key])
                for obs in bucket
                for key in _GENERIC_EXPLICIT_DECLARATION_KEYS
            )
            coverageKey = CoverageScope(
                scope.contextID, scope.partIDs, scope.measurementName, scope.sourceUnit,
                condition=None, profileID=self.id,
            )
            if not hasDeclaration:
                continue

            targetFlags = [_parseTargetPartID(obs) for obs in bucket]
            if any(present for present, _, _ in targetFlags):
                allValidTarget = all(present and valid for present, _, valid in targetFlags)
                hasAttributableTarget = (
                    any(present and valid for present, _, valid in targetFlags)
                    or (len(scope.partIDs) == 1 and any(not present for present, _, _ in targetFlags))
                )
                if not allValidTarget and hasAttributableTarget:
                    for obs, (present, _, valid) in zip(bucket, targetFlags):
                        if not present or not valid:
                            result.append((coverageKey, obs.issue("comparison_evidence_missing", "TargetPartID")))

            for label, isPresent, isValid in self._SCOPE_CHECKS:
                presentFlags = [isPresent(self, obs) for obs in bucket]
                validFlags = [present and isValid(self, obs) for obs, present in zip(bucket, presentFlags)]
                if not any(presentFlags) or all(validFlags):
                    continue
                if not any(validFlags) and all(presentFlags):
                    continue
                for obs, valid in zip(bucket, validFlags):
                    if not valid:
                        result.append((coverageKey, obs.issue("comparison_evidence_missing", label)))

            comparableFlags = [any(isNonEmptyValue(item.value) for item in obs.comparable) for obs in bucket]
            if any(comparableFlags) and not all(comparableFlags):
                for obs, hasComp in zip(bucket, comparableFlags):
                    if not hasComp:
                        result.append((coverageKey, obs.issue("comparison_evidence_missing", "comparable")))
        return result

    def ruleProfileName(
        self, observations: Sequence[SampleObservation], status: str
    ) -> str | None:
        if status in ("ready", "empty"):
            return self.id
        if any(
            key in obs.values and isNonEmptyValue(obs.values[key])
            for obs in observations
            for key in _GENERIC_EXPLICIT_DECLARATION_KEYS
        ):
            return self.id
        return None


FLOWQC_PROFILE = FlowQCRpuProfile()
GENERIC_PROFILE = GenericSampleContract()
SCOPE_ALL_OR_NONE_FIELDS: tuple[str, ...] = tuple(sorted((
    "TargetPartID",
    *(label for label, _, _ in GenericSampleContract._SCOPE_CHECKS),
)))
REGISTERED_PROFILES: tuple[SampleProfile, ...] = (FLOWQC_PROFILE, GENERIC_PROFILE)
PROFILES_BY_ID: Mapping[str, SampleProfile] = {profile.id: profile for profile in REGISTERED_PROFILES}


def profileActivationKeys() -> frozenset[str]:
    return frozenset().union(*(profile.activationKeys for profile in REGISTERED_PROFILES))


def selectProfile(values: Mapping[str, ConditionValue], units: Mapping[str, str]) -> SampleProfile:
    for profile in REGISTERED_PROFILES:
        if profile is GENERIC_PROFILE:
            continue
        if profile.matchesObservation(values, units):
            return profile
    return GENERIC_PROFILE
