"""Application-layer read-only specification for the sample statistics data contract."""
from dataclasses import dataclass
from typing import Literal

from infrastructure.file.Table import CSV_NULL_TEXT
from model.experiment.SampleProfiles import (
    CONTROL_PROOF_KEYS,
    DEFAULT_STRENGTH_METRICS,
    FLOWQC_DATA_SOURCE,
    FLOWQC_PROFILE,
    GENERIC_CONTRACT_VERSION,
    GENERIC_PROFILE,
    GENERIC_ROLE_CONDITIONS,
    GENERIC_STRENGTH_NAME_ALIASES,
    LIST_SEPARATOR,
    METRIC_ROLE_VALUES,
    NORMALIZATION_STATUS_READY,
    REGISTERED_PROFILES,
    REPLICATE_BASIS_READY,
    SAMPLE_QC_EXCLUDED_VALUES,
    SAMPLE_QC_EXCLUDE_PREFIX,
    SAMPLE_QC_READY,
    SAMPLE_STATISTICS_RULE_VERSION,
    SCOPE_ALL_OR_NONE_FIELDS,
    TECHNICAL_REPLICATE_BASES,
    TECHNICAL_REPLICATE_COMPANION_TOKENS,
    TECHNICAL_REPLICATE_JOINED,
    TECHNICAL_REPLICATE_REQUIRED_TOKEN,
    UNCLAIMED_QC_JOINED,
    UNCLAIMED_QC_TOKENS,
    UNCLAIMED_REPLICATE_VARIANT_JOINED,
)
from model.experiment.SampleTypes import MAX_SAFE_INTEGER


@dataclass(frozen=True)
class ContractConditionMatch:
    name: str
    value: str
    unit: str


@dataclass(frozen=True)
class ContractProfileSpec:
    id: str
    kind: Literal["generic", "builtin"]
    precedence: int
    activationKeys: tuple[str, ...]
    triggerCondition: ContractConditionMatch | None


@dataclass(frozen=True)
class ContractFieldSpec:
    name: str
    requirement: Literal["required", "conditional", "optional"]
    scope: Literal["record", "global", "record_or_global"]
    recommendedCsvPlacement: Literal["conditionColumns", "globalColumns"]
    unitPolicy: Literal["empty"]
    valueType: Literal["enum", "positive_int", "finite_number", "qc_status", "text", "semicolon_list"]
    allowedValues: tuple[str, ...]
    allowedPrefixes: tuple[str, ...]
    admittedValues: tuple[str, ...]
    aliases: tuple[str, ...]
    description: str


@dataclass(frozen=True)
class ControlProofBundleSpec:
    allOrNothing: bool
    fields: tuple[str, ...]
    invariants: tuple[str, ...]


@dataclass(frozen=True)
class StrengthMetricsSpec:
    defaultNames: tuple[str, ...]
    defaultNameUnitPolicy: Literal["empty_or_equal_to_metric_name"]
    genericNameAliases: tuple[str, ...]
    genericNameAllowedUnits: tuple[str, ...]
    customDeclarationField: str
    customOverridesDefaults: bool
    singleMetricRoleField: str
    singleMetricRoleAllowedOnMultiTarget: bool
    separator: str


@dataclass(frozen=True)
class ComparableConditionsSpec:
    minNonEmptyCount: int
    roleConditionsExcludedFromComparable: tuple[str, ...]
    recommendedExamples: tuple[str, ...]


@dataclass(frozen=True)
class ContractGuardrailsSpec:
    technicalReplicateRequiredToken: str
    technicalReplicateCompanionTokens: tuple[str, ...]
    technicalReplicateBlockedNames: tuple[str, ...]
    unclaimedQcBlockedNames: tuple[str, ...]
    unclaimedQcTokens: tuple[str, ...]
    unclaimedReplicateVariantNames: tuple[str, ...]
    blockedNameExemptionsPolicy: str
    csvParserNullLiterals: tuple[str, ...]
    contractDisallowedNullText: str
    directCsvBlankPartCell: str
    emptyConditionCell: str
    csvTextLeadingCharPolicy: Literal["avoid_leading_numeric_or_sign"]
    globalColumnsRequireUniformRows: bool
    groupUniquenessFields: tuple[str, ...]
    recordIdMustBeUnique: bool
    scopeAllOrNoneFields: tuple[str, ...]
    maxSafeInteger: int


@dataclass(frozen=True)
class CsvExampleSpec:
    id: str
    title: str
    usesSyntheticIds: bool
    recordIdColumn: str
    sampleIdColumn: str
    contextIdColumn: str
    partIdColumns: tuple[str, ...]
    targetColumns: tuple[str, ...]
    conditionColumns: tuple[str, ...]
    globalColumns: tuple[str, ...]
    partIdByName: bool
    contextIdByName: bool
    csv: str


@dataclass(frozen=True)
class SampleStatisticsContractSpec:
    ruleVersion: str
    contractVersion: str
    profiles: tuple[ContractProfileSpec, ...]
    fields: tuple[ContractFieldSpec, ...]
    controlProofBundle: ControlProofBundleSpec
    strengthMetrics: StrengthMetricsSpec
    comparableConditionRequirement: ComparableConditionsSpec
    guardrails: ContractGuardrailsSpec
    csvExamples: tuple[CsvExampleSpec, ...]


def _buildProfiles() -> tuple[ContractProfileSpec, ...]:
    profiles: list[ContractProfileSpec] = []
    for precedence, profile in enumerate(REGISTERED_PROFILES, start=1):
        isGeneric = profile is GENERIC_PROFILE
        trigger = (
            ContractConditionMatch("DataSource", FLOWQC_DATA_SOURCE, "")
            if profile is FLOWQC_PROFILE else None
        )
        profiles.append(ContractProfileSpec(
            id=profile.id,
            kind="generic" if isGeneric else "builtin",
            precedence=precedence,
            activationKeys=tuple(sorted(profile.activationKeys)),
            triggerCondition=trigger,
        ))
    return tuple(profiles)


def _buildFields() -> tuple[ContractFieldSpec, ...]:
    replicateBasisAllowed = tuple(sorted((REPLICATE_BASIS_READY, *TECHNICAL_REPLICATE_BASES)))
    sampleQcAllowed = (SAMPLE_QC_READY, *SAMPLE_QC_EXCLUDED_VALUES)
    return (
        ContractFieldSpec(
            name="ReplicateBasis",
            requirement="required",
            scope="record_or_global",
            recommendedCsvPlacement="globalColumns",
            unitPolicy="empty",
            valueType="enum",
            allowedValues=replicateBasisAllowed,
            allowedPrefixes=(),
            admittedValues=(REPLICATE_BASIS_READY,),
            aliases=("ReplicateType",),
            description=(
                "Canonical replicate basis declaration; only 'biological' qualifies for sample means. "
                "Do not supply conflicting ReplicateBasis and ReplicateType values."
            ),
        ),
        ContractFieldSpec(
            name="BiologicalReplicate",
            requirement="required",
            scope="record",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="positive_int",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Positive integer with empty unit, unique across all rows in the same biological replicate group "
                "(including excluded rows)."
            ),
        ),
        ContractFieldSpec(
            name="SampleQC",
            requirement="required",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="qc_status",
            allowedValues=sampleQcAllowed,
            allowedPrefixes=(SAMPLE_QC_EXCLUDE_PREFIX,),
            admittedValues=(SAMPLE_QC_READY,),
            aliases=(),
            description=(
                "Canonical lowercase sample-level QC status stored for audit. 'pass' admits the row; "
                "'exclude', 'fail', or 'exclude:<non-empty-non-none-reason>' excludes it from sample means."
            ),
        ),
        ContractFieldSpec(
            name="QCReason",
            requirement="optional",
            scope="record",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="text",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description="Optional audit note for excluded rows; must be empty ('') when SampleQC is 'pass'.",
        ),
        ContractFieldSpec(
            name="TargetPartID",
            requirement="conditional",
            scope="record",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="positive_int",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Positive integer GPCS part ID present in the row's partIdColumns to attribute a multi-part "
                "construct to one single part (always numeric in direct CSV even when partIdByName is true). "
                "Leave empty ('') on blank-control rows; apply all-or-none within the same scope."
            ),
        ),
        ContractFieldSpec(
            name="StrengthMetrics",
            requirement="conditional",
            scope="global",
            recommendedCsvPlacement="globalColumns",
            unitPolicy="empty",
            valueType="semicolon_list",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Semicolon-separated measurement column names treated as strength metrics. "
                "When declared, this list overrides default strength metrics rather than extending them."
            ),
        ),
        ContractFieldSpec(
            name="MetricRole",
            requirement="optional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="enum",
            allowedValues=METRIC_ROLE_VALUES,
            allowedPrefixes=(),
            admittedValues=("strength",),
            aliases=(),
            description=(
                "Optional role for single-metric experiments. On multi-target CSVs do not use MetricRole='strength' "
                "alone; declare StrengthMetrics in globalColumns instead (if both are present they must agree)."
            ),
        ),
        ContractFieldSpec(
            name="ReplicateGroup",
            requirement="optional",
            scope="record",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="text",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=("BiologicalReplicateGroup",),
            description=(
                "Optional label separating independent biological replicate groups that share identical "
                "comparable conditions; if both ReplicateGroup and BiologicalReplicateGroup are present on a row "
                "they must match. Apply all-or-none within the same scope."
            ),
        ),
        ContractFieldSpec(
            name="SampleStatisticsContract",
            requirement="optional",
            scope="record_or_global",
            recommendedCsvPlacement="globalColumns",
            unitPolicy="empty",
            valueType="enum",
            allowedValues=(GENERIC_CONTRACT_VERSION,),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description="Optional explicit contract version marker; when present it must equal 'gpcs-sample-v1'.",
        ),
        ContractFieldSpec(
            name="NormalizationScope",
            requirement="optional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="text",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Optional normalization batch label separating groups normalized against different calibration "
                "batches. Apply all-or-none within the same scope."
            ),
        ),
        ContractFieldSpec(
            name="NormalizationStatus",
            requirement="optional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="text",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(NORMALIZATION_STATUS_READY,),
            aliases=(),
            description=(
                "Optional non-empty non-none text (empty unit). Only exact uppercase 'COMPUTED' admits the row; "
                "any other valid text (e.g. 'SKIPPED') excludes the row with normalization_not_computed."
            ),
        ),
        ContractFieldSpec(
            name="ReferenceSampleIDs",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="semicolon_list",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together if any is supplied); disjoint from "
                "BackgroundSampleIDs and applied all-or-none within the same scope."
            ),
        ),
        ContractFieldSpec(
            name="BackgroundSampleIDs",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="semicolon_list",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together if any is supplied); disjoint from "
                "ReferenceSampleIDs and applied all-or-none within the same scope."
            ),
        ),
        ContractFieldSpec(
            name="ReferenceNReleased",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="positive_int",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together); positive integer equal to the "
                "number of IDs in ReferenceSampleIDs."
            ),
        ),
        ContractFieldSpec(
            name="BackgroundNReleased",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="positive_int",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together); positive integer equal to the "
                "number of IDs in BackgroundSampleIDs."
            ),
        ),
        ContractFieldSpec(
            name="ReferenceMedian",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="finite_number",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together); finite number that must match "
                "across all admitted rows in the same replicate group."
            ),
        ),
        ContractFieldSpec(
            name="BackgroundMedian",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="finite_number",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together); finite number that must match "
                "across all admitted rows in the same replicate group."
            ),
        ),
        ContractFieldSpec(
            name="ReferenceMinusBackground",
            requirement="conditional",
            scope="record_or_global",
            recommendedCsvPlacement="conditionColumns",
            unitPolicy="empty",
            valueType="finite_number",
            allowedValues=(),
            allowedPrefixes=(),
            admittedValues=(),
            aliases=(),
            description=(
                "Part of controlProofBundle (all 7 keys required together); positive finite number equal to "
                "ReferenceMedian - BackgroundMedian (rel_tol=1e-12), identical across admitted rows in the group."
            ),
        ),
    )


def _buildCsvExamples() -> tuple[CsvExampleSpec, ...]:
    return (
        CsvExampleSpec(
            id="single-part-rru",
            title="Single-part normalized strength (RRU)",
            usesSyntheticIds=True,
            recordIdColumn="ID",
            sampleIdColumn="Sample",
            contextIdColumn="Context",
            partIdColumns=("Part",),
            targetColumns=("RRU",),
            conditionColumns=("BiologicalReplicate", "SampleQC", "Medium", "Strain", "Time", "Addition:IPTG"),
            globalColumns=("ReplicateBasis",),
            partIdByName=False,
            contextIdByName=False,
            csv=(
                "ID,Sample,Context,Part,RRU,BiologicalReplicate,SampleQC,Medium,Strain,Time,Addition:IPTG,ReplicateBasis\n"
                "R1,S1,675,706,0.01349,1,pass,M9(gly),MG1655-ALT,5 h,1 mmol/L,biological\n"
                "R2,S2,675,706,0.01358,2,pass,M9(gly),MG1655-ALT,5 h,1 mmol/L,biological\n"
                "R3,S3,675,706,0.01394,3,pass,M9(gly),MG1655-ALT,5 h,1 mmol/L,biological\n"
                "R4,S4,675,706,0.01399,4,exclude:outlier_growth,M9(gly),MG1655-ALT,5 h,1 mmol/L,biological\n"
            ),
        ),
        CsvExampleSpec(
            id="multipart-custom-metric",
            title="Multi-part construct with TargetPartID, blank control, and custom StrengthMetrics (MEFL + OD600)",
            usesSyntheticIds=True,
            recordIdColumn="ID",
            sampleIdColumn="Sample",
            contextIdColumn="Context",
            partIdColumns=("Promoter", "RBS"),
            targetColumns=("MEFL", "OD600"),
            conditionColumns=("TargetPartID", "BiologicalReplicate", "SampleQC", "Medium", "Time"),
            globalColumns=("ReplicateBasis", "StrengthMetrics"),
            partIdByName=False,
            contextIdByName=False,
            csv=(
                "ID,Sample,Context,Promoter,RBS,MEFL,OD600,TargetPartID,BiologicalReplicate,SampleQC,Medium,Time,ReplicateBasis,StrengthMetrics\n"
                "R1,S1,675,706,1529,118.4,0.42,1529,1,pass,M9(gly),5 h,biological,MEFL\n"
                "R2,S2,675,706,1529,121.6,0.44,1529,2,pass,M9(gly),5 h,biological,MEFL\n"
                "R3,S3,675,706,1529,120.0,0.43,1529,3,pass,M9(gly),5 h,biological,MEFL\n"
                "BLK1,Blank1,675,None,None,0.1,0.05,,1,pass,M9(gly),5 h,biological,MEFL\n"
            ),
        ),
    )


def _buildContractSpec() -> SampleStatisticsContractSpec:
    defaultMetrics = tuple(sorted(DEFAULT_STRENGTH_METRICS))
    return SampleStatisticsContractSpec(
        ruleVersion=SAMPLE_STATISTICS_RULE_VERSION,
        contractVersion=GENERIC_CONTRACT_VERSION,
        profiles=_buildProfiles(),
        fields=_buildFields(),
        controlProofBundle=ControlProofBundleSpec(
            allOrNothing=True,
            fields=tuple(sorted(CONTROL_PROOF_KEYS)),
            invariants=(
                "If any field in controlProofBundle.fields is present on a row, all 7 fields must be present with empty units.",
                "ReferenceSampleIDs and BackgroundSampleIDs must be disjoint, non-empty semicolon-separated lists without duplicates.",
                "ReferenceNReleased and BackgroundNReleased must be positive integers equal to the counts of ReferenceSampleIDs and BackgroundSampleIDs.",
                "ReferenceMedian, BackgroundMedian, and ReferenceMinusBackground must be finite numbers with ReferenceMinusBackground > 0 and isclose(ReferenceMedian - BackgroundMedian, ReferenceMinusBackground, rel_tol=1e-12).",
                "All admitted rows in the same replicate group must carry identical (ReferenceMedian, BackgroundMedian, ReferenceMinusBackground) values.",
            ),
        ),
        strengthMetrics=StrengthMetricsSpec(
            defaultNames=defaultMetrics,
            defaultNameUnitPolicy="empty_or_equal_to_metric_name",
            genericNameAliases=GENERIC_STRENGTH_NAME_ALIASES,
            genericNameAllowedUnits=defaultMetrics,
            customDeclarationField="StrengthMetrics",
            customOverridesDefaults=True,
            singleMetricRoleField="MetricRole",
            singleMetricRoleAllowedOnMultiTarget=False,
            separator=LIST_SEPARATOR,
        ),
        comparableConditionRequirement=ComparableConditionsSpec(
            minNonEmptyCount=1,
            roleConditionsExcludedFromComparable=tuple(sorted(GENERIC_ROLE_CONDITIONS)),
            recommendedExamples=("Medium", "Strain", "Time", "Temperature", "Addition:IPTG"),
        ),
        guardrails=ContractGuardrailsSpec(
            technicalReplicateRequiredToken=TECHNICAL_REPLICATE_REQUIRED_TOKEN,
            technicalReplicateCompanionTokens=tuple(sorted(TECHNICAL_REPLICATE_COMPANION_TOKENS)),
            technicalReplicateBlockedNames=tuple(sorted(TECHNICAL_REPLICATE_JOINED)),
            unclaimedQcBlockedNames=tuple(sorted(UNCLAIMED_QC_JOINED)),
            unclaimedQcTokens=tuple(sorted(UNCLAIMED_QC_TOKENS)),
            unclaimedReplicateVariantNames=tuple(sorted(UNCLAIMED_REPLICATE_VARIANT_JOINED)),
            blockedNameExemptionsPolicy=(
                "Exact case-sensitive names in comparableConditionRequirement.roleConditionsExcludedFromComparable "
                "are exempt; any case/separator variants and unrecognized QC columns (including SourceQC) trigger records_only."
            ),
            csvParserNullLiterals=CSV_NULL_TEXT,
            contractDisallowedNullText="none",
            directCsvBlankPartCell=CSV_NULL_TEXT[0],
            emptyConditionCell="",
            csvTextLeadingCharPolicy="avoid_leading_numeric_or_sign",
            globalColumnsRequireUniformRows=True,
            groupUniquenessFields=("Sample", "BiologicalReplicate"),
            recordIdMustBeUnique=True,
            scopeAllOrNoneFields=SCOPE_ALL_OR_NONE_FIELDS,
            maxSafeInteger=MAX_SAFE_INTEGER,
        ),
        csvExamples=_buildCsvExamples(),
    )


_CONTRACT_SPEC = _buildContractSpec()


def sampleStatisticsContractSpec() -> SampleStatisticsContractSpec:
    """Return the immutable, live-constant-derived sample statistics contract specification."""
    return _CONTRACT_SPEC
