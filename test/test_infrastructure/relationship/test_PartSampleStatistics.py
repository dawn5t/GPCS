from hashlib import sha256
import json
import sqlite3

import pytest

from application.query.PartSampleStatistics import (
    PartSampleStatisticsQuery, SampleStatisticsRule,
    SampleStatisticsScopeUnavailable, SampleStatisticsSourceChanged,
)
from application.query.SelectionRead import ExportBudgetExceeded, SelectionExportLimits
from infrastructure.versioning.Datetime import Date
from model.environment.Environment import BaseEnvironment
from model.experiment.Gene import BaseGene
from model.experiment.Measurement import BaseMeasurement
from model.method.Method import BaseMethod
from model.method.Operation import BaseOperatingStep, BaseOperation
from model.quantity.Measure import BaseMeasure
from test_infrastructure.relationship.fixtures import makeDataset


def environment(values):
    return BaseEnvironment({BaseMeasure(name, value, "") for name, value in values.items()})


def makeStatisticsDataset(tmp_path):
    config, repos = makeDataset(tmp_path)
    repos["method"].deposit(BaseMethod(40, "Reviewed test method", BaseOperation([]),
                                      date=Date.fromString("2026-10-14")))
    exp = repos["experiment"].retrieveByID(1)
    exp.methodID = 40
    exp.globalEnvironment = environment({
        "DataSource": "FlowQC_RPU processed workbooks",
        "ReplicateType": "independent colonies; biological replicates",
        "Condition": "SD-ALL_40h",
    })
    exp.records = [
        BaseMeasurement(f"r{number}", BaseMeasure("RPU", value, ""), f"sample{number}",
                        gene=BaseGene(contextID=1, partIDs={3}), environment=environment({
                            "BiologicalReplicateGroup": "block",
                            "BiologicalReplicate": number,
                            "BackgroundSampleIDs": "control-a;control-b;control-c",
                            "ReferenceSampleIDs": "reference-a;reference-b;reference-c",
                            "BackgroundNReleased": 3,
                            "ReferenceNReleased": 3,
                            "BackgroundMedian": 2,
                            "ReferenceMedian": 7,
                            "ReferenceMinusBackground": 5,
                            "NormalizationScope": "same_date_condition",
                            "NormalizationStatus": "COMPUTED",
                            "QCStatus": "RELEASED_FOR_QUANTITATIVE_ANALYSIS",
                            "NoiseModelOutlier": "true" if number == 1 else "false",
                        }))
        for number, value in [(1, -2), (3, 4)]
    ]
    repos["experiment"].deposit(exp)
    return config, repos


def test_selected_experiment_returns_ready_summary_with_two_independent_observations(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    rule = SampleStatisticsRule(sha256(b"[]").hexdigest())
    query = PartSampleStatisticsQuery(config, rule=rule)
    result = query.read(3, 1, query.version(3, 1))
    assert (result.partID, result.experimentID, result.methodID) == (3, 1, 40)
    group, = result.groups
    assert (group.status, group.n, group.mean, group.sd) == ("ready", 2, 1, pytest.approx(4.242640687119285))
    assert (group.sourceUnit, group.condition) == ("", "SD-ALL_40h")
    assert (group.medium, group.cultureHours, group.host) == ("SD-All", 40, "Synthetic fixture")
    assert [(row.id, row.replicate, row.included) for row in group.records] == [
        ("r1", 1, True), ("r3", 3, True),
    ]


def sampleQuery(config, *, limits=None):
    return PartSampleStatisticsQuery(config, limits=limits, rule=SampleStatisticsRule(sha256(b"[]").hexdigest()))


def test_default_summary_uses_same_verified_group_as_manual_selection(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    query = sampleQuery(config)
    default = query.default(3)
    assert default.status == "ready"
    candidate = default.candidate
    assert (candidate.experimentID, candidate.n, candidate.mean) == (1, 2, 1)
    manual = query.read(3, 1, default.generation)
    assert candidate.groupID == manual.groups[0].id


def setCondition(record, name, value):
    record.environment.conditions = {measure for measure in record.environment if measure.name != name}
    if value is not None:
        record.environment.conditions.add(BaseMeasure(name, value, ""))


@pytest.mark.parametrize(("condition", "firstStatus", "firstN"), [
    ("SD-ALL_40h", "incomplete", None),
    ("separately recorded condition", "ready", 1),
])
def test_missing_reference_identity_blocks_only_potential_groups(tmp_path, condition, firstStatus, firstN):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    setCondition(exp.records[1], "Condition", condition)
    setCondition(exp.records[1], "ReferenceSampleIDs", None)
    repos["experiment"].deposit(exp)

    query = sampleQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    firstGroup = next(group for group in result.groups if group.records[0].id == "r1")
    assert (firstGroup.status, firstGroup.n) == (firstStatus, firstN)
    if firstN == 1:
        assert firstGroup.mean == -2 and firstGroup.sd is None
    secondGroup = next(group for group in result.groups if group.records[0].id == "r3")
    assert secondGroup.n is None
    assert any(issue.recordID == "r3" for issue in secondGroup.issues)


def test_malformed_source_row_preserves_usable_records_without_summary(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    path = tmp_path / "experiment" / "1" / "result.tsv"
    lines = path.read_text().splitlines()
    # Unknown gene reference leaves the row's membership unresolved.
    extraRow = lines[-1].split("\t")
    extraRow[0] = "missing gene"
    extraRow[lines[0].split("\t").index("gene")] = "999"
    path.write_text("\n".join([*lines, "\t".join(extraRow)]), encoding="utf-8")

    query = sampleQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    group, = result.groups
    assert (group.status, group.n, group.mean, group.sd) == ("incomplete", None, None, None)
    assert [record.id for record in group.records] == ["r1", "r3"]
    assert any(issue.recordID == "missing gene" for issue in result.issues)


def test_known_scope_for_unreadable_unrelated_environment(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    exp.records.append(BaseMeasurement("another part", BaseMeasure("RPU", 3, ""), "out-of-scope",
                                       gene=BaseGene(contextID=1, partIDs={7}),
                                       environment=environment({"Condition": "other"})))
    repos["experiment"].deposit(exp)
    resultPath = tmp_path / "experiment" / "1" / "result.tsv"
    lines = resultPath.read_text().splitlines()
    unrelated = lines[-1].split("\t")
    unrelated[lines[0].split("\t").index("environment")] = "999"
    resultPath.write_text("\n".join([*lines[:-1], "\t".join(unrelated)]), encoding="utf-8")

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert (group.status, group.n, group.mean) == ("ready", 2, 1)


def test_same_method_identity_with_changed_content_keeps_flowqc_ready_and_updates_fingerprint(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    query = sampleQuery(config)
    original = query.version(3, 1)
    originalFingerprint = query.read(3, 1, original).methodFingerprint
    method = repos["method"].retrieveByID(40)
    method.operation = BaseOperation([BaseOperatingStep("Amended documentation", "Updated text")])
    repos["method"].deposit(method)
    with pytest.raises(SampleStatisticsSourceChanged):
        query.read(3, 1, original)
    current = query.version(3, 1)
    assert current != original

    for reader in (query, PartSampleStatisticsQuery(config),
                   PartSampleStatisticsQuery(config, rule=SampleStatisticsRule("0" * 64))):
        result = reader.read(3, 1, current)
        assert result.methodFingerprint is not None and result.methodFingerprint != originalFingerprint
        group, = result.groups
        assert group.recordCount == 2
        assert (group.status, group.n, group.mean, group.medium) == ("ready", 2, 1, "SD-All")
        assert group.ruleProfile == "flowqc-rpu-v1"
    with pytest.raises(SampleStatisticsScopeUnavailable):
        query.version(3, 2)


def test_control_values_are_consistent_for_shared_reference_ids(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    setCondition(exp.records[1], "ReferenceMedian", 8)
    setCondition(exp.records[1], "ReferenceMinusBackground", 6)
    repos["experiment"].deposit(exp)

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "records_only" and group.n is None
    assert any(issue.code == "reference_conflict" and issue.recordID == "r3" for issue in group.issues)


@pytest.mark.parametrize(("wrongValue", "validValue"), [(False, -2), (True, 0.0), ("8.0", 0.0)])
def test_invalid_original_value_does_not_hide_verified_numeric_values(tmp_path, wrongValue, validValue):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    # A distinct stored value keeps these rows separate even in legacy catalogues.
    exp.records[0].result = BaseMeasure("RPU", validValue, "RPU")
    exp.records[1].result = BaseMeasure("RPU", wrongValue, "RPU")
    repos["experiment"].deposit(exp)

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.sourceUnit == "RPU"
    assert (group.status, group.n, group.mean, group.sd) == ("ready", 1, validValue, None)
    assert group.records[1].reason == "invalid_value"
    assert group.records[1].sourceValue == str(wrongValue)


def test_all_records_are_visible_when_qc_excludes_the_entire_group(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    for record in exp.records:
        setCondition(record, "QCStatus", "REJECTED")
    repos["experiment"].deposit(exp)
    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "empty"
    assert group.n is None and group.recordCount == 2
    assert [row.reason for row in group.records] == ["qc_not_released", "qc_not_released"]


def test_same_layer_condition_conflict_blocks_statistics(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    exp.globalEnvironment.conditions.add(BaseMeasure("Condition", "other", ""))
    repos["experiment"].deposit(exp)
    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "incomplete" and group.n is None
    assert any(issue.code == "condition_conflict" and issue.detail == "Condition" for issue in group.issues)


def test_deduplication_of_source_catalogue_cannot_silently_move_a_measure(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    path = tmp_path / "experiment" / "1" / "measure.json"
    quantities = json.loads(path.read_text())
    quantities.insert(1, quantities[0])
    path.write_text(json.dumps(quantities), encoding="utf-8")

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "incomplete" and group.n is None
    assert group.records[0].value == -2
    assert group.records[1].value is None and group.records[1].sourceValue == "4"


def test_complete_source_detects_missing_index_link(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    with sqlite3.connect(tmp_path / ".relationships" / "index.sqlite3") as connection:
        connection.execute("""DELETE FROM links WHERE entityType='part' AND entityID='3' AND kind='direct-records'
                              AND json_extract(payload,'$.experimentID')='1'
                              AND json_extract(payload,'$.recordID')='r3'""")
    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "incomplete" and group.n is None
    assert [row.id for row in group.records] == ["r1", "r3"]
    assert any(issue.code == "source_index_mismatch" and issue.recordID == "r3" for issue in group.issues)


def test_indexed_identity_replaced_under_same_scope_blocks_both_possible_groups(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    experiment = repos["experiment"].retrieveByID(1)
    other = experiment.records[1].clone()
    other.ID = "r4"
    other.sampleID = "sample4"
    setCondition(other, "Condition", "another documented condition")
    setCondition(other, "BiologicalReplicate", 4)
    experiment.records.append(other)
    repos["experiment"].deposit(experiment)

    query = sampleQuery(config)
    generation = query.version(3, 1)
    before = query.read(3, 1, generation)
    assert [group.n for group in before.groups] == [2, 1]

    # A source row is replaced without republishing the old relationship index.
    path = tmp_path / "experiment" / "1" / "result.tsv"
    header, first, second, third = path.read_text().splitlines()
    fields = header.split("\t")
    replacement = second.split("\t")
    replacement[fields.index("ID")] = "r-replacement"
    replacement[fields.index("environment")] = third.split("\t")[fields.index("environment")]
    path.write_text("\n".join([header, first, "\t".join(replacement), third]), encoding="utf-8")

    assert query.version(3, 1) == generation
    result = query.read(3, 1, generation)
    firstGroup, otherGroup = result.groups
    assert [row.id for row in firstGroup.records] == ["r1"]
    assert [row.id for row in otherGroup.records] == ["r-replacement", "r4"]
    for group in result.groups:
        assert (group.status, group.n, group.mean, group.sd) == ("incomplete", None, None, None)
        assert any(issue.code == "source_index_mismatch" and issue.recordID == "r3"
                   for issue in group.issues)


def test_aligned_nonfinite_source_row_is_an_evidenced_exclusion(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    directory = tmp_path / "experiment" / "1"
    path = directory / "result.tsv"
    header, first, second = path.read_text().splitlines()
    fields = header.split("\t")
    raw = second.split("\t")
    raw[fields.index("value")] = "nan"
    path.write_text("\n".join([header, first, "\t".join(raw)]), encoding="utf-8")
    measures = directory / "measure.json"
    quantities = json.loads(measures.read_text())
    quantities[int(raw[fields.index("measure")])]["value"] = float("nan")
    measures.write_text(json.dumps(quantities), encoding="utf-8")

    # An older on-disk index may hold this parsed nonfinite value in its link.
    with sqlite3.connect(tmp_path / ".relationships" / "index.sqlite3") as connection:
        ordinal, payload = connection.execute(
            """SELECT ordinal, payload FROM links WHERE entityType='part' AND entityID='3'
               AND kind='direct-records' AND json_extract(payload, '$.experimentID')='1'
               AND json_extract(payload, '$.recordID')='r3'"""
        ).fetchone()
        link = json.loads(payload)
        link["value"] = float("nan")
        connection.execute(
            """UPDATE links SET payload=? WHERE entityType='part' AND entityID='3'
               AND kind='direct-records' AND ordinal=?""",
            (json.dumps(link), ordinal),
        )

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert (group.status, group.n, group.mean, group.sd) == ("ready", 1, -2, None)
    assert [row.id for row in group.records if row.included] == ["r1"]
    invalid = group.records[1]
    assert (invalid.id, invalid.value, invalid.sourceValue, invalid.reason) == ("r3", None, "nan", "invalid_value")
    assert group.issues == []


@pytest.mark.parametrize(("sampleID", "replicate", "expectedStatus"), [
    ("sample1", 3, "records_only"),
    ("sample3", 1, "records_only"),
    ("", None, "ready"),
])
def test_qc_exclusion_does_not_hide_known_technical_repeat(tmp_path, sampleID, replicate, expectedStatus):
    config, repos = makeStatisticsDataset(tmp_path)
    experiment = repos["experiment"].retrieveByID(1)
    excluded = experiment.records[1]
    excluded.sampleID = sampleID
    setCondition(excluded, "BiologicalReplicate", replicate)
    setCondition(excluded, "QCStatus", "REJECTED")
    repos["experiment"].deposit(experiment)

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == expectedStatus
    assert group.records[1].reason == "qc_not_released"
    if expectedStatus == "records_only":
        assert group.n is None and group.mean is None
        assert any(issue.code == "independent_replicates_unverified" for issue in group.issues)
    else:
        assert group.n == 1 and group.mean == -2


@pytest.mark.parametrize("value", [2**53 + 1, -(2**53 + 1), float(2**53 + 2)])
def test_recorded_numeric_type_controls_exact_json_projection(tmp_path, value):
    config, repos = makeStatisticsDataset(tmp_path)
    experiment = repos["experiment"].retrieveByID(1)
    experiment.records[1].result = BaseMeasure("RPU", value, "")
    repos["experiment"].deposit(experiment)

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    row = group.records[1]
    assert row.sourceValue == str(value)
    if type(value) is int:
        assert (group.status, group.n, group.mean) == ("records_only", None, None)
        assert row.value is None and row.reason == "numeric_precision_unsupported"
        assert any(issue.code == "numeric_precision_unsupported" and issue.recordID == "r3"
                   for issue in group.issues)
    else:
        assert group.status == "ready" and group.n == 2 and row.value == value


def test_scope_mismatch_cannot_account_for_a_missing_physical_row(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    experiment = repos["experiment"].retrieveByID(1)
    experiment.records[1].gene = BaseGene(contextID=2, partIDs={3})
    experiment.records.append(BaseMeasurement("another part", BaseMeasure("RPU", 3, ""), "other",
                                              gene=BaseGene(contextID=1, partIDs={7})))
    repos["experiment"].deposit(experiment)

    query = sampleQuery(config)
    generation = query.version(3, 1)
    assert [group.status for group in query.read(3, 1, generation).groups] == ["ready", "ready"]
    path = tmp_path / "experiment" / "1" / "result.tsv"
    header, first, second, third = path.read_text().splitlines()
    geneColumn = header.split("\t").index("gene")
    otherPart = first.split("\t")
    otherPart[geneColumn] = third.split("\t")[geneColumn]
    # Keep the first indexed position but move its row outside the measured root.
    # Separately lose a physical row whose original membership cannot be proved here.
    path.write_text("\n".join([header, "\t".join(otherPart), second]), encoding="utf-8")

    result = query.read(3, 1, generation)
    group, = result.groups
    assert [record.id for record in group.records] == ["r3"]
    assert group.status == "incomplete" and group.n is None
    assert any(issue.code == "source_row_missing" and issue.recordID is None for issue in result.issues)


def test_budget_counts_returned_issues_when_no_group_is_available(tmp_path):
    config, _ = makeStatisticsDataset(tmp_path)
    path = tmp_path / "experiment" / "1" / "result.tsv"
    header, *data = path.read_text().splitlines()
    geneColumn = header.split("\t").index("gene")
    rows = [row.split("\t") for row in data]
    for row in rows:
        row[geneColumn] = "999"
    path.write_text("\n".join([header, *("\t".join(row) for row in rows)]), encoding="utf-8")

    query = sampleQuery(config, limits=SelectionExportLimits(maxProjectionBytes=64))
    with pytest.raises(ExportBudgetExceeded, match="measurement_projection"):
        query.read(3, 1, query.version(3, 1))


@pytest.mark.parametrize(("otherSource", "expectedStatus"), [
    (None, "incomplete"),
    ("separately recorded source", "ready"),
])
def test_unrecorded_origin_blocks_a_potentially_shared_group(tmp_path, otherSource, expectedStatus):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    exp.globalEnvironment.conditions = {measure for measure in exp.globalEnvironment
                                        if measure.name != "DataSource"}
    setCondition(exp.records[0], "DataSource", "FlowQC_RPU processed workbooks")
    setCondition(exp.records[1], "DataSource", otherSource)
    repos["experiment"].deposit(exp)

    query = sampleQuery(config)
    result = query.read(3, 1, query.version(3, 1))
    knownGroup, otherGroup = result.groups
    assert knownGroup.status == expectedStatus
    assert [row.id for row in knownGroup.records] == ["r1"]
    assert otherGroup.n is None and [row.id for row in otherGroup.records] == ["r3"]
    if otherSource is None:
        assert knownGroup.n is None
        assert any(issue.code == "source_origin_unverified" and issue.recordID == "r3"
                   for issue in knownGroup.issues)
    else:
        assert knownGroup.n == 1 and knownGroup.mean == -2


def test_sample_id_holding_only_whitespace_cannot_establish_independence(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    exp.records[1].sampleID = "   "
    repos["experiment"].deposit(exp)

    query = sampleQuery(config)
    group, = query.read(3, 1, query.version(3, 1)).groups
    assert group.status == "records_only" and group.n is None
    assert group.records[1].sampleID == "   "
    assert group.records[1].reason == "independent_replicates_unverified"


@pytest.mark.parametrize(("limits", "failure"), [
    (SelectionExportLimits(maxFileBytes=32), "source_bytes"),
    (SelectionExportLimits(maxSourceRecords=1), "source_records"),
    (SelectionExportLimits(maxProjectionBytes=512), "measurement_projection"),
])
def test_budget_does_not_publish_partial_measurements(tmp_path, limits, failure):
    config, _ = makeStatisticsDataset(tmp_path)
    query = sampleQuery(config, limits=limits)
    with pytest.raises(ExportBudgetExceeded, match=failure):
        query.read(3, 1, query.version(3, 1))
