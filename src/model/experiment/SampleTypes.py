"""Pure value types for sample statistics contracts, profiles, and read results."""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal


ConditionValue = str | int | float | bool | None
GroupStatus = Literal["ready", "empty", "records_only", "incomplete"]
MAX_SAFE_INTEGER = 2**53 - 1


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
    conditionConflict: bool = False
    conditionInterpreted: bool = False
    ruleProfile: str | None = None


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
class PartStrengthCandidate:
    experimentID: int
    experimentName: str
    groupID: str
    methodID: int | None
    measurementName: str
    sourceUnit: str
    condition: str | None
    contextID: int | None
    contextName: str | None
    host: str | None
    medium: str | None
    cultureHours: int | None
    mean: float
    n: int
    conditionConflict: bool = False
    conditionInterpreted: bool = False
    conditions: tuple[SampleStatisticsCondition, ...] = ()


@dataclass(frozen=True)
class GroupScope:
    contextID: int | None
    partIDs: tuple[int, ...]
    measurementName: str
    sourceUnit: str


@dataclass(frozen=True)
class CoverageScope:
    contextID: int | None
    partIDs: tuple[int, ...]
    measurementName: str | None = None
    sourceUnit: str | None = None
    condition: str | None = None
    profileID: str | None = None


@dataclass(frozen=True)
class ExperimentMetricContext:
    allMetrics: frozenset[str]
    strengthRoleMetrics: frozenset[str]
    globalMetricRole: ConditionValue
    globalMetricRoleUnit: str


@dataclass(frozen=True)
class SampleObservation:
    scope: GroupScope
    record: SampleStatisticsRecord
    values: Mapping[str, ConditionValue]
    units: Mapping[str, str]
    globalValues: Mapping[str, ConditionValue]
    globalUnits: Mapping[str, str]
    localKeys: frozenset[str]
    comparable: tuple[SampleStatisticsCondition, ...]
    referenceIDs: tuple[str, ...]
    backgroundIDs: tuple[str, ...]
    precisionLimited: bool = False
    hasIssues: bool = False
    profileID: str = ""

    def issue(self, code: str, detail: str | None = None) -> SampleStatisticsIssue:
        return SampleStatisticsIssue(code, self.record.id, self.record.sourcePosition, detail)
