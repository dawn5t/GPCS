"""Behavioral and single-source-of-truth tests for the sample statistics contract spec."""
import ast
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from application.maintenance.RelationshipBatch import relationshipBatch
from application.query.PartSampleStatistics import PartSampleStatisticsQuery
from application.query.SampleStatisticsSpec import (
    SampleStatisticsContractSpec, sampleStatisticsContractSpec,
)
from application.registration.Experiment import ExperimentFileRegistration
from infrastructure.database.StaticResource import TemplateDB
from infrastructure.file.Table import CSV_NULL_TEXT, MeasuredTableFile, MeasuredValue
from infrastructure.localization.Lookup import LookupTranslation
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.context.Translation import TranslationalContext
from model.context.Unit import BaseUnit, TranslationUnit
from model.experiment import SampleGroups, SampleProfiles, SampleTypes
from model.part.Functionality import BaseFunctionality
from model.part.Part import BasePart
from model.template.FileTemplate import FileTemplate, TemplateFile
from model.template.TemplateRepository import FileTemplateRepository
from test_infrastructure.relationship.fixtures import makeDataset


def _importedNames(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                found.add(node.module)
            for alias in node.names:
                found.add(f"{node.module or ''}.{alias.name}".lstrip("."))
    return found


def test_contract_spec_is_immutable_and_preserves_layering():
    spec = sampleStatisticsContractSpec()
    assert isinstance(spec, SampleStatisticsContractSpec)
    with pytest.raises(FrozenInstanceError):
        spec.ruleVersion = "mutated"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        spec.fields[0].name = "mutated"  # type: ignore[misc]
    assert isinstance(spec.profiles, tuple)
    assert isinstance(spec.fields, tuple)
    assert isinstance(spec.csvExamples, tuple)

    assert not hasattr(SampleTypes, "SampleStatisticsContractSpec")
    assert SampleGroups.MAX_SAFE_INTEGER == SampleTypes.MAX_SAFE_INTEGER == 2**53 - 1
    profilesImports = _importedNames(Path(SampleProfiles.__file__))
    assert not any(name.startswith(("application", "infrastructure.file")) for name in profilesImports)


def test_contract_spec_matches_live_core_constants_and_guards():
    spec = sampleStatisticsContractSpec()
    assert spec.ruleVersion == SampleProfiles.SAMPLE_STATISTICS_RULE_VERSION == "gpcs-sample-v2"
    assert spec.contractVersion == SampleProfiles.GENERIC_CONTRACT_VERSION == "gpcs-sample-v1"

    assert [(profile.id, profile.kind, profile.precedence) for profile in spec.profiles] == [
        (SampleProfiles.FLOWQC_PROFILE.id, "builtin", 1),
        (SampleProfiles.GENERIC_PROFILE.id, "generic", 2),
    ]
    flowqc = spec.profiles[0]
    assert flowqc.activationKeys == tuple(sorted(SampleProfiles.FLOWQC_PROFILE.activationKeys))
    assert flowqc.triggerCondition is not None
    assert (flowqc.triggerCondition.name, flowqc.triggerCondition.value, flowqc.triggerCondition.unit) == (
        "DataSource", SampleProfiles.FLOWQC_DATA_SOURCE, "",
    )
    generic = spec.profiles[1]
    assert generic.activationKeys == tuple(sorted(SampleProfiles.GENERIC_PROFILE.activationKeys))
    assert generic.triggerCondition is None

    coveredRoleKeys = {field.name for field in spec.fields} | {
        alias for field in spec.fields for alias in field.aliases
    }
    assert coveredRoleKeys == SampleProfiles.GENERIC_ROLE_CONDITIONS
    assert spec.comparableConditionRequirement.roleConditionsExcludedFromComparable == tuple(
        sorted(SampleProfiles.GENERIC_ROLE_CONDITIONS)
    )
    assert spec.comparableConditionRequirement.minNonEmptyCount == 1

    fieldsByName = {field.name: field for field in spec.fields}
    assert len(fieldsByName) == len(spec.fields)
    for field in spec.fields:
        assert field.scope in ("record", "global", "record_or_global")
        assert field.recommendedCsvPlacement in ("conditionColumns", "globalColumns")
        assert field.unitPolicy == "empty"

    sampleQc = fieldsByName["SampleQC"]
    assert sampleQc.allowedValues == (
        SampleProfiles.SAMPLE_QC_READY, *SampleProfiles.SAMPLE_QC_EXCLUDED_VALUES,
    )
    assert sampleQc.allowedPrefixes == (SampleProfiles.SAMPLE_QC_EXCLUDE_PREFIX,)
    assert sampleQc.admittedValues == (SampleProfiles.SAMPLE_QC_READY,)

    normStatus = fieldsByName["NormalizationStatus"]
    assert normStatus.valueType == "text"
    assert normStatus.allowedValues == ()
    assert normStatus.allowedPrefixes == ()
    assert normStatus.admittedValues == (SampleProfiles.NORMALIZATION_STATUS_READY,)

    repBasis = fieldsByName["ReplicateBasis"]
    assert repBasis.allowedValues == tuple(sorted((
        SampleProfiles.REPLICATE_BASIS_READY, *SampleProfiles.TECHNICAL_REPLICATE_BASES,
    )))
    assert repBasis.admittedValues == (SampleProfiles.REPLICATE_BASIS_READY,)
    assert repBasis.aliases == ("ReplicateType",)

    assert spec.controlProofBundle.allOrNothing is True
    assert spec.controlProofBundle.fields == tuple(sorted(SampleProfiles.CONTROL_PROOF_KEYS))
    assert set(spec.controlProofBundle.fields).issubset(fieldsByName)

    strength = spec.strengthMetrics
    assert strength.defaultNames == tuple(sorted(SampleProfiles.DEFAULT_STRENGTH_METRICS))
    assert strength.defaultNameUnitPolicy == "empty_or_equal_to_metric_name"
    assert strength.genericNameAliases == SampleProfiles.GENERIC_STRENGTH_NAME_ALIASES
    assert strength.genericNameAllowedUnits == tuple(sorted(SampleProfiles.DEFAULT_STRENGTH_METRICS))
    assert strength.customDeclarationField == "StrengthMetrics"
    assert strength.customOverridesDefaults is True
    assert strength.singleMetricRoleField == "MetricRole"
    assert strength.singleMetricRoleAllowedOnMultiTarget is False
    assert strength.separator == SampleProfiles.LIST_SEPARATOR

    guardrails = spec.guardrails
    assert guardrails.technicalReplicateRequiredToken == SampleProfiles.TECHNICAL_REPLICATE_REQUIRED_TOKEN
    assert guardrails.technicalReplicateCompanionTokens == tuple(
        sorted(SampleProfiles.TECHNICAL_REPLICATE_COMPANION_TOKENS)
    )
    assert guardrails.technicalReplicateBlockedNames == tuple(sorted(SampleProfiles.TECHNICAL_REPLICATE_JOINED))
    assert guardrails.unclaimedQcBlockedNames == tuple(sorted(SampleProfiles.UNCLAIMED_QC_JOINED))
    assert guardrails.unclaimedQcTokens == tuple(sorted(SampleProfiles.UNCLAIMED_QC_TOKENS))
    assert guardrails.unclaimedReplicateVariantNames == tuple(
        sorted(SampleProfiles.UNCLAIMED_REPLICATE_VARIANT_JOINED)
    )
    assert guardrails.csvParserNullLiterals == CSV_NULL_TEXT == ("None", "none")
    assert guardrails.contractDisallowedNullText == "none"
    assert guardrails.directCsvBlankPartCell == "None"
    assert guardrails.emptyConditionCell == ""
    assert guardrails.csvTextLeadingCharPolicy == "avoid_leading_numeric_or_sign"
    assert guardrails.globalColumnsRequireUniformRows is True
    assert guardrails.groupUniquenessFields == ("Sample", "BiologicalReplicate")
    assert guardrails.recordIdMustBeUnique is True
    assert guardrails.scopeAllOrNoneFields == SampleProfiles.SCOPE_ALL_OR_NONE_FIELDS
    assert guardrails.maxSafeInteger == SampleTypes.MAX_SAFE_INTEGER == 9007199254740991

    for nullText in guardrails.csvParserNullLiterals:
        assert MeasuredTableFile.parseValueWithUnit(nullText) == MeasuredValue(None, "")
    for blocked in guardrails.technicalReplicateBlockedNames:
        assert SampleProfiles.isTechnicalReplicateKey(blocked)
    for companion in guardrails.technicalReplicateCompanionTokens:
        assert SampleProfiles.isTechnicalReplicateKey(
            f"{guardrails.technicalReplicateRequiredToken}_{companion}"
        )
    assert not SampleProfiles.isTechnicalReplicateKey("PlateWell")
    for roleKey in SampleProfiles.GENERIC_ROLE_CONDITIONS:
        assert not SampleProfiles.isUnclaimedQcOrDeviationKey(roleKey, SampleProfiles.GENERIC_ROLE_CONDITIONS)
        assert not SampleProfiles.isUnclaimedReplicateVariantKey(roleKey, SampleProfiles.GENERIC_ROLE_CONDITIONS)
    assert SampleProfiles.isUnclaimedQcOrDeviationKey("SourceQC", SampleProfiles.GENERIC_ROLE_CONDITIONS)
    assert SampleProfiles.isUnclaimedQcOrDeviationKey("sampleqc", SampleProfiles.GENERIC_ROLE_CONDITIONS)
    assert SampleProfiles.isUnclaimedReplicateVariantKey("Replicate_Basis", SampleProfiles.GENERIC_ROLE_CONDITIONS)


def _registerExample(config, csvPath: Path, example):
    registration = ExperimentFileRegistration(config)
    entryByName = {entry.argumentName: entry.ID for entry in registration.metadataSpecification("CSV")}
    metadata = {
        entryByName["name"]: example.title,
        entryByName["date"]: "2026-12-15",
        entryByName["author"]: "Spec Test",
        entryByName["methodID"]: 1,
        entryByName["recordIdColumn"]: example.recordIdColumn,
        entryByName["sampleIdColumn"]: example.sampleIdColumn,
        entryByName["contextIdColumn"]: example.contextIdColumn,
        entryByName["partIdColumns"]: list(example.partIdColumns),
        entryByName["targetColumns"]: list(example.targetColumns),
        entryByName["conditionColumns"]: list(example.conditionColumns),
        entryByName["globalColumns"]: list(example.globalColumns),
        entryByName["partIdByName"]: example.partIdByName,
        entryByName["contextIdByName"]: example.contextIdByName,
    }
    csvPath.write_text(example.csv, encoding="utf-8")
    with relationshipBatch(config, eager=True):
        result = registration.registerFileCombination("CSV", [str(csvPath)], metadata)
    assert result.successful, result.message
    assert result.ID > 0
    return result.ID


def test_csv_examples_register_and_evaluate_end_to_end(tmp_path):
    config, repos = makeDataset(tmp_path)
    for partID in (706, 1529):
        repos["part"].deposit(BasePart(partID, BaseFunctionality(), name=f"Synthetic Part {partID}"))
    child = BaseUnit("Component", references=ReferenceList([]))
    unit = TranslationUnit("Container", RBS=child)
    repos["context"].deposit(TranslationalContext(675, "E. coli", unit, "Synthetic Context 675"))
    csvTemplate = TemplateFile(
        "synthetic-csv", ".csv",
        staticPath=str(tmp_path / "nonexistent-template"),
        translation=LookupTranslation({}),
    )
    FileTemplateRepository(TemplateDB(config.staticResource)).deposit(
        FileTemplate(1, "CSV", "experiment", [csvTemplate], subtype="CSV")
    )

    spec = sampleStatisticsContractSpec()
    examples = {example.id: example for example in spec.csvExamples}
    assert set(examples) == {"single-part-rru", "multipart-custom-metric"}

    for example in examples.values():
        assert example.usesSyntheticIds is True
        assert example.partIdByName is False
        assert example.contextIdByName is False

    query = PartSampleStatisticsQuery(config)

    singleExpID = _registerExample(config, tmp_path / "single.csv", examples["single-part-rru"])
    singleGen = query.version(706, singleExpID)
    singleResult = query.read(706, singleExpID, singleGen)
    assert singleResult.issues == []
    singleGroup, = singleResult.groups
    assert singleGroup.status == "ready"
    assert singleGroup.ruleProfile == "gpcs-sample-v1"
    assert singleGroup.measurementName == "RRU"
    assert singleGroup.n == 3
    assert singleGroup.mean == pytest.approx((0.01349 + 0.01358 + 0.01394) / 3)
    assert [(row.id, row.included, row.reason) for row in singleGroup.records] == [
        ("R1_1", True, None),
        ("R2_1", True, None),
        ("R3_1", True, None),
        ("R4_1", False, "qc_excluded"),
    ]

    multiExpID = _registerExample(config, tmp_path / "multi.csv", examples["multipart-custom-metric"])
    targetGen = query.version(1529, multiExpID)
    targetResult = query.read(1529, multiExpID, targetGen)
    assert targetResult.issues == []
    targetByMetric = {group.measurementName: group for group in targetResult.groups}
    assert set(targetByMetric) == {"MEFL", "OD600"}
    mefl = targetByMetric["MEFL"]
    assert (mefl.status, mefl.n, mefl.mean, mefl.ruleProfile) == ("ready", 3, pytest.approx(120.0), "gpcs-sample-v1")
    od600 = targetByMetric["OD600"]
    assert od600.status == "records_only"
    assert {issue.code for issue in od600.issues} == {"measurement_not_supported"}

    backboneGen = query.version(706, multiExpID)
    backboneResult = query.read(706, multiExpID, backboneGen)
    assert backboneResult.issues == []
    backboneByMetric = {group.measurementName: group for group in backboneResult.groups}
    assert set(backboneByMetric) == {"MEFL", "OD600"}
    assert backboneByMetric["MEFL"].status == "records_only"
    assert {issue.code for issue in backboneByMetric["MEFL"].issues} == {"combined_parts"}
    assert backboneByMetric["OD600"].status == "records_only"
    assert {issue.code for issue in backboneByMetric["OD600"].issues} == {"measurement_not_supported"}
