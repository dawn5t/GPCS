"""Public-seam behavioral tests for generic sample statistics contracts and profiles."""
import ast
from pathlib import Path

from application.query.PartSampleStatistics import PartSampleStatisticsQuery
from infrastructure.versioning.Datetime import Date
from model.environment.Environment import BaseEnvironment
from model.experiment.Gene import BaseGene
from model.experiment.Measurement import BaseMeasurement
from model.method.Method import BaseMethod
from model.method.Operation import BaseOperation
from model.quantity.Measure import BaseMeasure
from test_infrastructure.relationship.test_PartSampleStatistics import (
    environment, makeStatisticsDataset, sampleQuery, setCondition,
)


def test_unlinked_blank_gene_control_row_does_not_mark_group_incomplete(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    resultPath = tmp_path / "experiment" / "1" / "result.tsv"
    lines = resultPath.read_text(encoding="utf-8").splitlines()
    fields = lines[0].split("\t")
    blankRow = lines[-1].split("\t")
    blankRow[fields.index("ID")] = "blank-ctrl"
    blankRow[fields.index("sample")] = "blank-1"
    blankRow[fields.index("gene")] = "None"
    resultPath.write_text("\n".join([*lines, "\t".join(blankRow)]), encoding="utf-8")

    query = sampleQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    assert not any(issue.code == "source_membership_unverified" for issue in result.issues)
    group, = result.groups
    assert (group.status, group.n, group.mean) == ("ready", 2, 1)
    assert not any(issue.code == "source_membership_unverified" for issue in group.issues)


def test_malformed_row_with_literal_none_gene_still_blocks_coverage(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    resultPath = tmp_path / "experiment" / "1" / "result.tsv"
    lines = resultPath.read_text(encoding="utf-8").splitlines()
    fields = lines[0].split("\t")
    shifted = lines[-1].split("\t")
    shifted[fields.index("ID")] = "shifted-row"
    shifted[fields.index("gene")] = "None"
    # Drop the trailing column so row shape is invalid even though gene reads "None".
    shifted = shifted[:-1]
    resultPath.write_text("\n".join([*lines, "\t".join(shifted)]), encoding="utf-8")

    query = sampleQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    group, = result.groups
    assert group.status == "incomplete" and group.n is None
    assert any(issue.code == "source_membership_unverified" and issue.recordID == "shifted-row"
               for issue in result.issues)


def test_indexed_link_pointing_to_unlinked_gene_row_still_detects_index_mismatch(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    resultPath = tmp_path / "experiment" / "1" / "result.tsv"
    lines = resultPath.read_text(encoding="utf-8").splitlines()
    fields = lines[0].split("\t")
    second = lines[2].split("\t")
    second[fields.index("gene")] = "None"
    resultPath.write_text("\n".join([lines[0], lines[1], "\t".join(second)]), encoding="utf-8")

    query = sampleQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    group, = result.groups
    assert group.status == "incomplete" and group.n is None
    assert any(issue.code == "source_index_mismatch" and issue.recordID == "r3" for issue in group.issues)


def test_sample_contract_modules_form_acyclic_dag_and_expose_single_source_constants():
    from application.query.PartSampleStatistics import SAMPLE_STATISTICS_RULE_VERSION as QUERY_RULE_VERSION
    from model.experiment import SampleGroups, SampleProfiles, SampleTypes

    assert SampleProfiles.SAMPLE_STATISTICS_RULE_VERSION == "gpcs-sample-v2"
    assert QUERY_RULE_VERSION == SampleProfiles.SAMPLE_STATISTICS_RULE_VERSION
    assert SampleProfiles.profileActivationKeys() == frozenset({
        "DataSource", "ReplicateBasis", "ReplicateType", "SampleStatisticsContract",
    })
    for name in (
        "ConditionValue", "GroupStatus", "SampleStatisticsIssue", "SampleStatisticsCondition",
        "SampleStatisticsRecord", "SampleStatisticsGroup", "PartSampleStatistics", "PartStrengthCandidate",
    ):
        assert hasattr(SampleGroups, name)
        assert getattr(SampleGroups, name) is getattr(SampleTypes, name)

    def importedModules(modulePath: Path) -> set[str]:
        tree = ast.parse(modulePath.read_text(encoding="utf-8"))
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

    typesImports = importedModules(Path(SampleTypes.__file__))
    profilesImports = importedModules(Path(SampleProfiles.__file__))
    assert not any("SampleProfiles" in item or "SampleGroups" in item for item in typesImports)
    assert not any("SampleGroups" in item for item in profilesImports)


def test_flowqc_method_41_unlocks_without_whitelist_and_separates_sd_to_sc_gal_and_raw_channels(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    repos["method"].deposit(BaseMethod(41, "Yeast terminator FlowQC", BaseOperation([]),
                                       date=Date.fromString("2026-10-14")))
    exp = repos["experiment"].retrieveByID(1)
    exp.methodID = 41
    setCondition(exp.records[0], "Condition", "SD>SC-Gal_16h")
    setCondition(exp.records[1], "Condition", "SC-Gal_16h")
    auxiliary = BaseMeasurement("aux1", BaseMeasure("GatedFluorescenceMedian", 512.0, "AU"), "sample1",
                                gene=BaseGene(contextID=1, partIDs={3}),
                                environment=environment({"Condition": "SD>SC-Gal_16h"}))
    exp.records.append(auxiliary)
    repos["experiment"].deposit(exp)

    query = PartSampleStatisticsQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    assert result.methodID == 41
    byKey = {(g.measurementName, g.condition): g for g in result.groups}
    directTransfer = byKey[("RPU", "SD>SC-Gal_16h")]
    adapted = byKey[("RPU", "SC-Gal_16h")]
    rawAux = byKey[("GatedFluorescenceMedian", "SD>SC-Gal_16h")]

    assert (directTransfer.status, directTransfer.n, directTransfer.mean) == ("ready", 1, -2)
    assert (directTransfer.medium, directTransfer.cultureHours, directTransfer.conditionInterpreted) == (
        "SD-All → SC-Gal", 16, True,
    )
    assert directTransfer.ruleProfile == "flowqc-rpu-v1"
    assert (adapted.status, adapted.medium, adapted.cultureHours) == ("ready", "SC-Gal", 16)
    assert directTransfer.id != adapted.id
    assert rawAux.status == "records_only"
    assert (rawAux.medium, rawAux.cultureHours, rawAux.conditionInterpreted) == (None, None, False)
    assert query.default(3).status == "ready"


def _depositGenericExperiment(
    tmp_path,
    *,
    records,
    globalConditions=None,
    methodID=None,
    experimentID=10,
):
    from model.experiment.Experiment import BaseExperiment
    from test_infrastructure.relationship.fixtures import makeDataset

    config, repos = makeDataset(tmp_path)
    globalEnv = environment(globalConditions or {})
    exp = BaseExperiment(
        experimentID,
        name=f"Generic {experimentID}",
        methodID=methodID,
        date=Date.fromString("2026-12-01"),
        globalEnvironment=globalEnv,
    )
    exp.records = records
    repos["experiment"].deposit(exp)
    return config, repos


def _genericRow(
    recordID,
    sampleID,
    value,
    *,
    metric="RRU",
    unit="RRU",
    partIDs=(3,),
    contextID=1,
    conditions=None,
    measureConditions=None,
):
    condSet = set()
    for name, val in (conditions or {}).items():
        condSet.add(BaseMeasure(name, val, ""))
    for measure in (measureConditions or ()):
        condSet.add(measure)
    gene = None if contextID is None and not partIDs else BaseGene(contextID=contextID, partIDs=set(partIDs))
    return BaseMeasurement(
        recordID,
        BaseMeasure(metric, value, unit),
        sampleID,
        gene=gene,
        environment=BaseEnvironment(condSet),
    )


def test_slice13_generic_single_part_rru_zero_n1_exclude_and_no_method(tmp_path):
    records = [
        _genericRow(
            "g1", "s1", 0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9(gly)", "Strain": "MG1655"},
            measureConditions=[BaseMeasure("Time", 5.0, "h"), BaseMeasure("Addition:IPTG", 1, "mmol/L")],
        ),
        _genericRow(
            "g2", "s2", 0.5,
            conditions={"BiologicalReplicate": 2, "SampleQC": "exclude:outlier_growth", "Medium": "M9(gly)", "Strain": "MG1655"},
            measureConditions=[BaseMeasure("Time", 5.0, "h"), BaseMeasure("Addition:IPTG", 1, "mmol/L")],
        ),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path,
        records=records,
        globalConditions={"ReplicateBasis": "biological", "SampleStatisticsContract": "gpcs-sample-v1"},
        methodID=None,
    )
    query = PartSampleStatisticsQuery(config)
    result = query.read(3, 10, query.version(3, 10))
    assert result.methodID is None and result.methodFingerprint is None
    group, = result.groups
    assert (group.status, group.n, group.mean, group.sd) == ("ready", 1, 0.0, None)
    assert (group.medium, group.cultureHours, group.conditionConflict) == ("M9(gly)", 5, False)
    assert group.ruleProfile == "gpcs-sample-v1"
    assert [(r.id, r.included, r.reason, r.replicate) for r in group.records] == [
        ("g1", True, None, 1),
        ("g2", False, "qc_excluded", 2),
    ]
    default = query.default(3)
    assert default.status == "ready"
    assert (default.candidate.experimentID, default.candidate.methodID, default.candidate.mean, default.candidate.n) == (
        10, None, 0.0, 1,
    )


def test_slice13_generic_sample_qc_exclude_branches(tmp_path):
    # (a) excluded row omitting BiologicalReplicate key passes when sampleID is non-empty
    records = [
        _genericRow("g1", "s1", 2.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("g2", "s2", 9.0, conditions={"SampleQC": "exclude:low_events", "Medium": "M9"}),
    ]
    config, repos = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert (group.status, group.n, group.mean) == ("ready", 1, 2.0)

    # (b) excluded row with blank sampleID blocks group
    exp = repos["experiment"].retrieveByID(10)
    exp.records[1].sampleID = "  "
    repos["experiment"].deposit(exp)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert group.status == "records_only" and group.n is None
    assert any(issue.code == "independent_replicates_unverified" for issue in group.issues)

    # (c) excluded row with explicitly invalid BiologicalReplicate=0 blocks group
    exp = repos["experiment"].retrieveByID(10)
    exp.records[1].sampleID = "s2"
    setCondition(exp.records[1], "BiologicalReplicate", 0)
    repos["experiment"].deposit(exp)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert group.status == "records_only" and group.n is None
    assert any(issue.code == "independent_replicates_unverified" for issue in group.issues)


def test_slice13_generic_normalization_status_and_replicate_group_aliases(tmp_path):
    records = [
        _genericRow(
            "g1", "s1", 4.0,
            conditions={
                "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "LB",
                "NormalizationStatus": "COMPUTED",
                "ReplicateGroup": "blk-A", "BiologicalReplicateGroup": "blk-A",
            },
        ),
        _genericRow(
            "g2", "s2", 8.0,
            conditions={
                "BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "LB",
                "NormalizationStatus": "SKIPPED",
                "ReplicateGroup": "blk-A",
            },
        ),
    ]
    config, repos = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert (group.status, group.n, group.mean, group.replicateGroup) == ("ready", 1, 4.0, "blk-A")
    assert group.records[1].reason == "normalization_not_computed"

    # Literal "None" in NormalizationStatus blocks group as normalization_unverified
    exp = repos["experiment"].retrieveByID(10)
    setCondition(exp.records[1], "NormalizationStatus", "None")
    repos["experiment"].deposit(exp)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert group.status == "records_only" and any(i.code == "normalization_unverified" for i in group.issues)

    # Conflicting ReplicateGroup vs BiologicalReplicateGroup on g1 makes valid peer group g2 incomplete
    exp = repos["experiment"].retrieveByID(10)
    setCondition(exp.records[1], "NormalizationStatus", "COMPUTED")
    setCondition(exp.records[0], "BiologicalReplicateGroup", "blk-B")
    repos["experiment"].deposit(exp)
    groups = query.read(3, 10, query.version(3, 10)).groups
    conflictGroup = next(g for g in groups if any(r.id == "g1" for r in g.records))
    validPeer = next(g for g in groups if any(r.id == "g2" for r in g.records))
    assert conflictGroup.status == "incomplete" and validPeer.status == "incomplete"
    assert any(i.code == "comparison_evidence_missing" for i in conflictGroup.issues)

    # Non-string ReplicateGroup=1 blocks as comparison_evidence_missing
    exp = repos["experiment"].retrieveByID(10)
    setCondition(exp.records[0], "BiologicalReplicateGroup", None)
    setCondition(exp.records[0], "ReplicateGroup", 1)
    setCondition(exp.records[1], "ReplicateGroup", 1)
    repos["experiment"].deposit(exp)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert group.status == "records_only"
    assert any(i.code == "comparison_evidence_missing" for i in group.issues)


def test_slice13_strength_metrics_metric_role_and_unit_rules(tmp_path):
    # Multi-target with StrengthMetrics="MEFL" admits MEFL and keeps OD600 records_only
    records = [
        _genericRow("m1", "s1", 100.0, metric="MEFL", unit="MEFL",
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("m2", "s2", 200.0, metric="MEFL", unit="MEFL",
                    conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("o1", "s1", 0.4, metric="OD600", unit="",
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("o2", "s2", 0.5, metric="OD600", unit="",
                    conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
    ]
    config, repos = _depositGenericExperiment(
        tmp_path, records=records,
        globalConditions={"ReplicateBasis": "biological", "StrengthMetrics": "MEFL"},
    )
    query = PartSampleStatisticsQuery(config)
    byMetric = {g.measurementName: g for g in query.read(3, 10, query.version(3, 10)).groups}
    assert (byMetric["MEFL"].status, byMetric["MEFL"].n, byMetric["MEFL"].mean) == ("ready", 2, 150.0)
    assert byMetric["OD600"].status == "records_only"
    assert any(i.code == "measurement_not_supported" for i in byMetric["OD600"].issues)

    # Default Strength with RRU unit passes; RPU with contradictory AU unit stays records_only
    records2 = [
        _genericRow("st1", "s1", 1.5, metric="strength", unit="RRU",
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("bad1", "s1", 1.5, metric="RPU", unit="AU",
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
    ]
    from model.experiment.Experiment import BaseExperiment
    exp2 = BaseExperiment(11, name="Default units", date=Date.fromString("2026-12-02"),
                          globalEnvironment=environment({"ReplicateBasis": "biological"}))
    exp2.records = records2
    repos["experiment"].deposit(exp2)
    byMetric2 = {g.measurementName: g for g in query.read(3, 11, query.version(3, 11)).groups}
    assert byMetric2["strength"].status == "ready"
    assert byMetric2["RPU"].status == "records_only"
    assert any(i.code == "measurement_not_supported" for i in byMetric2["RPU"].issues)


def test_slice13_multipart_target_part_id_and_optional_control_proof(tmp_path):
    records = [
        _genericRow(
            "mp1", "s1", 1.0, partIDs=(3, 7, 32),
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "TargetPartID": 3},
        ),
        _genericRow(
            "mp2", "s2", 3.0, partIDs=(3, 7, 32),
            conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9", "TargetPartID": 3},
        ),
    ]
    config, repos = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    targetGroup, = query.read(3, 10, query.version(3, 10)).groups
    assert (targetGroup.status, targetGroup.n, targetGroup.mean, targetGroup.partIDs) == ("ready", 2, 2.0, (3, 7, 32))
    assert query.default(3).status == "ready"

    backboneGroup, = query.read(7, 10, query.version(7, 10)).groups
    assert backboneGroup.status == "records_only"
    assert any(i.code == "combined_parts" for i in backboneGroup.issues)
    assert query.default(7).status == "empty"

    # Partial / invalid control proof key (e.g., ReferenceSampleIDs="s1;s1") must fail-closed
    exp = repos["experiment"].retrieveByID(10)
    for row in exp.records:
        setCondition(row, "ReferenceSampleIDs", "s1;s1")
    repos["experiment"].deposit(exp)
    badCtrlGroup, = query.read(3, 10, query.version(3, 10)).groups
    assert badCtrlGroup.status == "records_only"
    assert any(i.code == "comparison_evidence_missing" for i in badCtrlGroup.issues)


def test_slice13_non_integer_time_and_historical_raw_rule_profile_is_none(tmp_path):
    records = [
        _genericRow(
            "t1", "s1", 2.0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"},
            measureConditions=[BaseMeasure("Time", 2.5, "h")],
        ),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert (group.status, group.medium, group.cultureHours) == ("ready", "M9", None)
    assert any(c.name == "Time" and c.value == 2.5 and c.unit == "h" for c in group.conditions)

    # Historical raw experiment 1 from makeDataset has no contract keys -> ruleProfile is None
    rawGroup, = query.read(3, 1, query.version(3, 1)).groups
    assert rawGroup.status == "records_only" and rawGroup.ruleProfile is None


def test_slice14_technical_replicates_stay_grouped_as_records_only_without_poisoning_default(tmp_path):
    records = [
        _genericRow(
            "tr1", "s1", 1.0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "TechnicalReplicate": 1},
        ),
        _genericRow(
            "tr2", "s2", 2.0,
            conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9", "TechnicalReplicate": 2},
        ),
        _genericRow(
            "ti1", "s3", 3.0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "LB", "Technical Injections": 2},
        ),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    groups = {g.medium: g for g in query.read(3, 10, query.version(3, 10)).groups}
    # TechRep=1 and TechRep=2 must land in ONE group (not split TechRep=1 out as ready).
    m9 = groups["M9"]
    assert m9.recordCount == 2 and m9.status == "records_only" and m9.n is None
    assert any(i.code == "technical_replicates_unsupported" for i in m9.issues)
    lb = groups["LB"]
    assert lb.status == "records_only" and any(i.code == "technical_replicates_unsupported" for i in lb.issues)
    # Must NOT poison /default into incomplete.
    assert query.default(3).status == "empty"


def test_slice14_replicate_basis_technical_conflicts_and_spaced_variants(tmp_path):
    for basis in ("technical", "parallel_wells", "repeated_sampling"):
        sub = tmp_path / basis
        records = [_genericRow("r1", "s1", 1.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"})]
        config, _ = _depositGenericExperiment(sub, records=records, globalConditions={"ReplicateBasis": basis})
        group, = PartSampleStatisticsQuery(config).read(3, 10, PartSampleStatisticsQuery(config).version(3, 10)).groups
        assert group.status == "records_only"
        assert any(i.code == "technical_replicates_unsupported" for i in group.issues)

    # ReplicateBasis vs ReplicateType semantic conflict -> independent_replicates_unverified (not condition_conflict)
    subConflict = tmp_path / "conflict"
    records = [_genericRow("r1", "s1", 1.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"})]
    config, _ = _depositGenericExperiment(
        subConflict, records=records,
        globalConditions={"ReplicateBasis": "biological", "ReplicateType": "technical parallel wells"},
    )
    q = PartSampleStatisticsQuery(config)
    group, = q.read(3, 10, q.version(3, 10)).groups
    assert group.status == "records_only"
    assert any(i.code == "independent_replicates_unverified" for i in group.issues)
    assert not any(i.code == "condition_conflict" for i in group.issues)

    # Spaced variant "Replicate Basis" blocks as independent_replicates_unverified
    subSpaced = tmp_path / "spaced"
    records = [_genericRow("r1", "s1", 1.0, conditions={
        "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "Replicate Basis": "technical",
    })]
    config, _ = _depositGenericExperiment(
        subSpaced, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    q = PartSampleStatisticsQuery(config)
    group, = q.read(3, 10, q.version(3, 10)).groups
    assert group.status == "records_only"
    assert any(i.code == "independent_replicates_unverified" for i in group.issues)


def test_slice14_unclaimed_qc_note_stays_in_same_group_and_isolates_clean_conditions(tmp_path):
    records = [
        _genericRow("m9_1", "s1", 1.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("m9_2", "s2", 2.0, conditions={
            "BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9", "QCNote": "contaminated",
        }),
        _genericRow("lb_1", "s3", 5.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "LB"}),
        _genericRow("lb_2", "s4", 7.0, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "LB"}),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    groups = {g.medium: g for g in query.read(3, 10, query.version(3, 10)).groups}
    # M9 rows land together and fail cleanly as records_only (never split out m9_1 as ready, never poison LB or /default).
    assert groups["M9"].recordCount == 2 and groups["M9"].status == "records_only"
    assert any(i.code == "qc_unverified" for i in groups["M9"].issues)
    assert (groups["LB"].status, groups["LB"].n, groups["LB"].mean) == ("ready", 2, 6.0)
    default = query.default(3)
    assert default.status == "ready" and default.candidate.medium == "LB" and default.candidate.mean == 6.0


def test_slice14_flowqc_blocks_unclaimed_qc_and_unknown_contract_version(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    setCondition(exp.records[0], "Data Use Status", "do_not_pool")
    repos["experiment"].deposit(exp)
    query = PartSampleStatisticsQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.recordCount == 2 and group.status == "records_only"
    assert any(i.code == "qc_unverified" for i in group.issues)

    # Unknown SampleStatisticsContract blocks FlowQC pre-dispatch
    exp = repos["experiment"].retrieveByID(1)
    setCondition(exp.records[0], "Data Use Status", None)
    exp.globalEnvironment.conditions.add(BaseMeasure("SampleStatisticsContract", "gpcs-sample-v99", ""))
    repos["experiment"].deposit(exp)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "records_only"
    assert any(i.code == "contract_version_unsupported" for i in group.issues)


def test_slice14_global_metric_role_multi_target_and_reference_construct_separation(tmp_path):
    # Global MetricRole=strength on multi-target experiment must NOT promote OD600
    records = [
        _genericRow("r1", "s1", 2.0, metric="MEFL", unit="MEFL",
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("r2", "s1", 0.5, metric="OD600", unit="",
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
    ]
    config, repos = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological", "MetricRole": "strength"},
    )
    query = PartSampleStatisticsQuery(config)
    for group in query.read(3, 10, query.version(3, 10)).groups:
        assert group.status == "records_only"
        assert any(i.code == "comparison_evidence_missing" for i in group.issues)

    # Distinct ReferenceConstruct values remain in separate groups
    from model.experiment.Experiment import BaseExperiment
    exp2 = BaseExperiment(11, name="Ref constructs", date=Date.fromString("2026-12-03"),
                          globalEnvironment=environment({"ReplicateBasis": "biological"}))
    exp2.records = [
        _genericRow("rc1", "s1", 1.0, conditions={
            "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "ReferenceConstruct": "J23101",
        }),
        _genericRow("rc2", "s2", 9.0, conditions={
            "BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9", "ReferenceConstruct": "J23119",
        }),
    ]
    repos["experiment"].deposit(exp2)
    groups = query.read(3, 11, query.version(3, 11)).groups
    assert len(groups) == 2
    assert sorted(g.mean for g in groups) == [1.0, 9.0]


def test_slice14_role_units_literal_none_pass_qcreason_whitespace_dup_and_scoped_incomplete(tmp_path):
    # 1. Non-empty unit on BiologicalReplicate, SampleQC=pass + non-empty QCReason, whitespace duplicate sampleID
    records = [
        _genericRow(
            "u1", "s1", 1.0,
            conditions={"SampleQC": "pass", "Medium": "M9"},
            measureConditions=[BaseMeasure("BiologicalReplicate", 1, "h")],
        ),
        _genericRow(
            "q1", "s2", 2.0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "QCReason": "suspicious", "Medium": "LB"},
        ),
        _genericRow(
            "d1", "s3", 3.0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "SOC"},
        ),
        _genericRow(
            "d2", " s3 ", 4.0,
            conditions={"BiologicalReplicate": 2, "SampleQC": "exclude:outlier", "Medium": "SOC"},
        ),
        _genericRow(
            "n1", "s4", 5.0,
            conditions={"BiologicalReplicate": 1, "SampleQC": "None", "Medium": "TB"},
        ),
    ]
    config, repos = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    byMed = {g.medium: g for g in query.read(3, 10, query.version(3, 10)).groups}
    assert byMed["M9"].status == "records_only" and any(i.code == "independent_replicates_unverified" for i in byMed["M9"].issues)
    assert byMed["LB"].status == "records_only" and any(i.code == "qc_unverified" for i in byMed["LB"].issues)
    assert byMed["SOC"].status == "records_only" and any(i.code == "independent_replicates_unverified" for i in byMed["SOC"].issues)
    assert byMed["TB"].status == "records_only" and any(i.code == "qc_unverified" for i in byMed["TB"].issues)

    # 2. Partial TargetPartID & empty comparable scoped incomplete propagation
    from model.experiment.Experiment import BaseExperiment
    exp2 = BaseExperiment(11, name="Scoped incomplete", date=Date.fromString("2026-12-04"),
                          globalEnvironment=environment({"ReplicateBasis": "biological"}))
    exp2.records = [
        _genericRow("p1", "s1", 1.0, partIDs=(3, 7), conditions={
            "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "TargetPartID": 3,
        }),
        _genericRow("p2", "s2", 2.0, partIDs=(3, 7), conditions={
            "BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9",
        }),
    ]
    repos["experiment"].deposit(exp2)
    groups = query.read(3, 11, query.version(3, 11)).groups
    assert all(g.status == "incomplete" for g in groups)
    assert any(i.code == "comparison_evidence_missing" for g in groups for i in g.issues)

    # 3. ContextID = 0 (positiveID -> None) and TargetPartID with non-empty unit -> comparison_evidence_missing
    exp3 = BaseExperiment(12, name="Missing context", date=Date.fromString("2026-12-04"),
                          globalEnvironment=environment({"ReplicateBasis": "biological"}))
    exp3.records = [
        _genericRow("nc1", "s1", 1.0, partIDs=(3,), contextID=0, conditions={
            "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9",
        }),
        _genericRow("tp1", "s2", 2.0, partIDs=(3, 7), contextID=1,
                    conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"},
                    measureConditions=[BaseMeasure("TargetPartID", 3, "bp")]),
    ]
    repos["experiment"].deposit(exp3)
    groups3 = query.read(3, 12, query.version(3, 12)).groups
    ncGroup = next(g for g in groups3 if g.records[0].id == "nc1")
    tpGroup = next(g for g in groups3 if g.records[0].id == "tp1")
    assert ncGroup.contextID is None and ncGroup.status == "records_only"
    assert any(i.code == "comparison_evidence_missing" for i in ncGroup.issues)
    assert tpGroup.status == "records_only"
    assert any(i.code == "comparison_evidence_missing" for i in tpGroup.issues)


def test_slice15_read_experiment_condition_keys_reads_only_headers_and_fails_open(tmp_path):
    from infrastructure.database.ExperimentMetadata import readExperimentConditionKeys

    expDir = tmp_path / "exp-minimal"
    expDir.mkdir()
    # Deliberately omit result.tsv and measure.json to prove zero full-table reading.
    (expDir / "global.tsv").write_text(
        "name\tvalue\tunit\nReplicateBasis\tbiological\t\n温度\t37\t°C\n",
        encoding="utf-8",
    )
    (expDir / "environment.tsv").write_text(
        "Addition:IPTG\tunit(Addition:IPTG)\tSampleQC\tunit(SampleQC)\n1\tmmol/L\tpass\t\n",
        encoding="utf-8",
    )
    keys = readExperimentConditionKeys(str(expDir), maxFileBytes=4096)
    assert keys == frozenset({"ReplicateBasis", "温度", "Addition:IPTG", "SampleQC"})

    # Oversized file returns None so StrengthPublication does not skip it.
    assert readExperimentConditionKeys(str(expDir), maxFileBytes=16) is None

    # Corrupt UTF-8 returns None.
    (expDir / "environment.tsv").write_bytes(b"\xff\xfeinvalid")
    assert readExperimentConditionKeys(str(expDir), maxFileBytes=4096) is None

    # Missing required table returns None.
    (expDir / "environment.tsv").unlink()
    assert readExperimentConditionKeys(str(expDir), maxFileBytes=4096) is None


def test_slice15_strength_defaults_revision_2_conditions_roundtrip_and_corrupt_payload(tmp_path):
    import json
    import sqlite3
    import pytest
    from application.maintenance.RebuildRelationships import rebuildRelationships
    from infrastructure.relationship.Index import RelationshipIndexUnavailable

    records = [
        _genericRow(
            "g1", "s1", 1.25,
            conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9(gly)", "Strain": "MG1655"},
            measureConditions=[BaseMeasure("Addition:IPTG", 1, "mmol/L"), BaseMeasure("Temperature", 37, "°C")],
        ),
        _genericRow(
            "g2", "s2", 1.75,
            conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9(gly)", "Strain": "MG1655"},
            measureConditions=[BaseMeasure("Addition:IPTG", 1, "mmol/L"), BaseMeasure("Temperature", 37, "°C")],
        ),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    default = query.default(3)
    manual, = query.read(3, 10, default.generation).groups
    assert default.status == "ready"
    assert default.candidate.conditions == tuple(manual.conditions)
    assert any(c.name == "Addition:IPTG" and c.value == 1 and c.unit == "mmol/L" for c in default.candidate.conditions)

    dbFile = tmp_path / ".relationships" / "strength-defaults.sqlite3"
    with sqlite3.connect(dbFile) as conn:
        revision, = conn.execute("SELECT revision FROM publication").fetchone()
        assert revision == 2
        conn.execute("UPDATE publication SET revision=1")
    with pytest.raises(RelationshipIndexUnavailable):
        query.default(3)
    assert rebuildRelationships(config)["status"] == "ready"
    assert query.default(3).status == "ready"

    # Corrupt conditions payload must map cleanly to RelationshipIndexUnavailable (503)
    with sqlite3.connect(dbFile) as conn:
        raw, = conn.execute("SELECT payload FROM candidates WHERE partID=3 AND experimentID=10").fetchone()
        broken = json.loads(raw)
        broken["conditions"] = "not-a-list"
        conn.execute("UPDATE candidates SET payload=? WHERE partID=3 AND experimentID=10", (json.dumps(broken),))
    with pytest.raises(RelationshipIndexUnavailable):
        query.default(3)


def test_slice15_lossless_prefilter_never_swallows_corrupt_candidate_incomplete(tmp_path):
    from application.maintenance.RebuildRelationships import rebuildRelationships
    from model.experiment.Experiment import BaseExperiment
    from test_infrastructure.relationship.fixtures import makeDataset

    config, repos = makeDataset(tmp_path)
    # 1. Non-candidate raw experiment with duplicate record ID in result.tsv -> skipped safely (empty, not incomplete)
    rawPath = tmp_path / "experiment" / "1" / "result.tsv"
    rawLines = rawPath.read_text(encoding="utf-8").splitlines()
    rawPath.write_text("\n".join([*rawLines, rawLines[1]]), encoding="utf-8")
    assert rebuildRelationships(config)["status"] == "ready"
    assert PartSampleStatisticsQuery(config).default(3).status == "empty"

    # 2. Candidate experiment carrying ReplicateBasis with duplicate ID in result.tsv -> must surface incomplete
    exp = BaseExperiment(
        10, name="Corrupt candidate", date=Date.fromString("2026-12-05"),
        globalEnvironment=environment({"ReplicateBasis": "biological"}),
    )
    exp.records = [
        _genericRow("dup", "s1", 1.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("r2", "s2", 2.0, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
    ]
    repos["experiment"].deposit(exp)
    candPath = tmp_path / "experiment" / "10" / "result.tsv"
    candLines = candPath.read_text(encoding="utf-8").splitlines()
    fields = candLines[0].split("\t")
    second = candLines[2].split("\t")
    second[fields.index("ID")] = "dup"
    candPath.write_text("\n".join([candLines[0], candLines[1], "\t".join(second)]), encoding="utf-8")
    assert rebuildRelationships(config)["status"] == "ready"
    assert PartSampleStatisticsQuery(config).default(3).status == "incomplete"


def test_slice15_oversized_candidate_conditions_becomes_incomplete_and_group_order_is_deterministic(tmp_path):
    # 1. Oversized candidate payload (> 16 KiB) -> incomplete instead of silent truncation
    huge = "x" * 17000
    records = [
        _genericRow("big1", "s1", 2.0, conditions={
            "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "LongNote": huge,
        }),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path / "big", records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    # Manual read still succeeds within projection budget, while default refuses silent truncation.
    manual, = query.read(3, 10, query.version(3, 10)).groups
    assert manual.status == "ready"
    default = query.default(3)
    assert default.status == "incomplete" and default.candidate is None

    # 2. Deterministic group ordering between single-part and multi-part TargetPartID groups
    singleRow = _genericRow("o1", "s1", 1.0, partIDs=(3,), conditions={
        "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9",
    })
    multiRow = _genericRow("o2", "s2", 9.0, partIDs=(3, 7), conditions={
        "BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "TargetPartID": 3,
    })
    configA, _ = _depositGenericExperiment(
        tmp_path / "orderA", records=[singleRow, multiRow], globalConditions={"ReplicateBasis": "biological"},
    )
    configB, _ = _depositGenericExperiment(
        tmp_path / "orderB", records=[multiRow, singleRow], globalConditions={"ReplicateBasis": "biological"},
    )
    candA = PartSampleStatisticsQuery(configA).default(3).candidate
    candB = PartSampleStatisticsQuery(configB).default(3).candidate
    assert candA.mean == candB.mean == 1.0


def test_slice13_all_excluded_technical_replicates_reports_records_only_not_empty(tmp_path):
    records = [
        _genericRow("t1", "s1", 1.0, conditions={"BiologicalReplicate": 1, "SampleQC": "exclude:outlier", "Medium": "M9"}),
        _genericRow("t2", "s2", 2.0, conditions={"BiologicalReplicate": 2, "SampleQC": "fail", "Medium": "M9"}),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "technical"},
    )
    query = PartSampleStatisticsQuery(config)
    group, = query.read(3, 10, query.version(3, 10)).groups
    assert group.status == "records_only"
    assert any(i.code == "technical_replicates_unsupported" for i in group.issues)


def test_review_r1_unclaimed_replicate_variants_stay_in_group_and_block_on_excluded_rows(tmp_path):
    # 1. Generic multi-row group: 1 row with spaced "Replicate Basis" (both pass and exclude:outlier) cannot split out clean rows
    for qc_val, subname in (("pass", "gen_pass"), ("exclude:outlier", "gen_excl")):
        records = [
            _genericRow("r1", "s1", 10.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
            _genericRow("r2", "s2", 10.2, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
            _genericRow("r3", "s3", 1.0, conditions={
                "BiologicalReplicate": 3, "SampleQC": qc_val, "Medium": "M9", "Replicate Basis": "technical",
            }),
        ]
        config, _ = _depositGenericExperiment(
            tmp_path / subname, records=records, globalConditions={"ReplicateBasis": "biological"},
        )
        query = PartSampleStatisticsQuery(config)
        group, = query.read(3, 10, query.version(3, 10)).groups
        assert group.recordCount == 3 and group.status == "records_only"
        assert any(i.code == "independent_replicates_unverified" for i in group.issues)
        assert query.default(3).status == "empty"

    # 2. FlowQC multi-row group: ReplicateBasis or spaced Replicate Type on 1 row stays in ONE group and blocks default
    for field_name, subname in (("ReplicateBasis", "fq_basis"), ("Replicate Type", "fq_type")):
        config, repos = makeStatisticsDataset(tmp_path / subname)
        exp = repos["experiment"].retrieveByID(1)
        setCondition(exp.records[0], field_name, "technical")
        repos["experiment"].deposit(exp)
        query = PartSampleStatisticsQuery(config)
        group, = query.read(3, 1, query.version(3, 1)).groups
        assert group.recordCount == 2 and group.status == "records_only"
        assert any(i.code == "independent_replicates_unverified" for i in group.issues)
        assert query.default(3).status == "empty"


def test_review_r1_omitted_plus_invalid_optional_discriminator_cannot_escape_as_ready(tmp_path):
    # Omitted ReplicateGroup on r1/r2 + invalid ReplicateGroup="None" on r3 -> incomplete (NO biased ready mean!)
    records = [
        _genericRow("r1", "s1", 10.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("r2", "s2", 10.2, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("r3", "s3", 1.0, conditions={
            "BiologicalReplicate": 3, "SampleQC": "pass", "Medium": "M9", "ReplicateGroup": "None",
        }),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path / "rep_group", records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    groups = query.read(3, 10, query.version(3, 10)).groups
    assert all(g.status == "incomplete" for g in groups)
    assert query.default(3).status == "incomplete"

    # Same for omitted NormalizationScope on r1/r2 + invalid numeric NormalizationScope=123 on r3
    records_ns = [
        _genericRow("r1", "s1", 10.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("r2", "s2", 10.2, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
        _genericRow("r3", "s3", 1.0, conditions={
            "BiologicalReplicate": 3, "SampleQC": "pass", "Medium": "M9", "NormalizationScope": 123,
        }),
    ]
    config_ns, _ = _depositGenericExperiment(
        tmp_path / "norm_scope", records=records_ns, globalConditions={"ReplicateBasis": "biological"},
    )
    query_ns = PartSampleStatisticsQuery(config_ns)
    groups_ns = query_ns.read(3, 10, query_ns.version(3, 10)).groups
    assert all(g.status == "incomplete" for g in groups_ns)
    assert query_ns.default(3).status == "incomplete"


def test_review_r1_joined_case_qc_middle_qc_and_techrep_guards(tmp_path):
    # 1. All-caps/lowercase QCSTATUS, qcnote (1 of 3 rows), Control_QC_Status -> single records_only group
    for key, val, subname in (
        ("QCSTATUS", "FAILED", "qcstatus"),
        ("qcnote", "contaminated", "qcnote"),
        ("Control_QC_Status", "FAILED", "mid_qc"),
    ):
        records = [
            _genericRow("r1", "s1", 10.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
            _genericRow("r2", "s2", 10.2, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9"}),
            _genericRow("r3", "s3", 1.0, conditions={"BiologicalReplicate": 3, "SampleQC": "pass", "Medium": "M9", key: val}),
        ]
        config, _ = _depositGenericExperiment(
            tmp_path / subname, records=records, globalConditions={"ReplicateBasis": "biological"},
        )
        query = PartSampleStatisticsQuery(config)
        group, = query.read(3, 10, query.version(3, 10)).groups
        assert group.recordCount == 3 and group.status == "records_only"
        assert any(i.code == "qc_unverified" for i in group.issues)

    # 2. FlowQC group with unclaimed lowercase sampleqc -> records_only
    config_fq, repos_fq = makeStatisticsDataset(tmp_path / "fq_sampleqc")
    exp_fq = repos_fq["experiment"].retrieveByID(1)
    setCondition(exp_fq.records[0], "sampleqc", "exclude:bad")
    repos_fq["experiment"].deposit(exp_fq)
    group_fq, = PartSampleStatisticsQuery(config_fq).read(3, 1, PartSampleStatisticsQuery(config_fq).version(3, 1)).groups
    assert group_fq.recordCount == 2 and group_fq.status == "records_only"
    assert any(i.code == "qc_unverified" for i in group_fq.issues)

    # 3. Joined TECHREP=1 / TECHREP=2 -> single records_only group (technical_replicates_unsupported)
    records_tr = [
        _genericRow("r1", "s1", 10.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9", "TECHREP": 1}),
        _genericRow("r2", "s2", 10.2, conditions={"BiologicalReplicate": 2, "SampleQC": "pass", "Medium": "M9", "TECHREP": 2}),
    ]
    config_tr, _ = _depositGenericExperiment(
        tmp_path / "techrep", records=records_tr, globalConditions={"ReplicateBasis": "biological"},
    )
    group_tr, = PartSampleStatisticsQuery(config_tr).read(3, 10, PartSampleStatisticsQuery(config_tr).version(3, 10)).groups
    assert group_tr.recordCount == 2 and group_tr.status == "records_only"
    assert any(i.code == "technical_replicates_unsupported" for i in group_tr.issues)


def test_review_r1_corrupt_sqlite_candidate_field_types_fail_closed(tmp_path):
    import json
    import sqlite3
    import pytest
    from infrastructure.relationship.Index import RelationshipIndexUnavailable

    records = [
        _genericRow("r1", "s1", 2.0, conditions={"BiologicalReplicate": 1, "SampleQC": "pass", "Medium": "M9"}),
    ]
    config, _ = _depositGenericExperiment(
        tmp_path, records=records, globalConditions={"ReplicateBasis": "biological"},
    )
    query = PartSampleStatisticsQuery(config)
    assert query.default(3).status == "ready"
    sd_path = tmp_path / ".relationships" / "strength-defaults.sqlite3"
    with sqlite3.connect(sd_path) as db:
        raw = json.loads(db.execute("SELECT payload FROM candidates WHERE partID=3").fetchone()[0])

    for bad_payload in (
        {**raw, "conditions": [{"name": 123, "value": {"bad": 1}, "unit": None}]},
        {**raw, "mean": "not-a-number"},
        {**raw, "n": 0},
    ):
        with sqlite3.connect(sd_path) as db:
            db.execute("UPDATE candidates SET payload=? WHERE partID=3", (json.dumps(bad_payload),))
            db.commit()
        with pytest.raises(RelationshipIndexUnavailable):
            query.default(3)






