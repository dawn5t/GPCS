from pathlib import Path
import json
import sqlite3
from unittest.mock import patch

import pytest

from application.query.PartSelectionExport import (
    ExportBudgetExceeded, ExportRootUnavailable, PartSelectionExportQuery,
    SelectionBatchOutOfScope, SelectionExportLimits, SelectionVersionChanged,
)
from infrastructure.database.StaticResource import BaseStaticResource
from model.experiment.Gene import BaseGene
from model.environment.Environment import BaseEnvironment
from model.experiment.Measurement import BaseMeasurement
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureValue import MeasureValue
from infrastructure.statistics.Distribution import DiscreteDistribution
from infrastructure.relationship.Index import RelationshipIndexUnavailable
from test_infrastructure.relationship.fixtures import makeDataset


def test_selection_reads_original_measurements_with_known_missing_objects(tmp_path):
    config, _ = makeDataset(tmp_path)
    query = PartSelectionExportQuery(config)
    result = query.prepare([3], "direct")
    assert result.rootPartIDs == (3,)
    assert [part.ID for part in result.parts] == [3]
    assert [(item.ID, [row.ID for row in item.records]) for item in result.experiments] == [
        (1, ["same"]), (3, ["same"]),
    ]
    assert result.experiments[0].records[0].measure.value == 1
    assert result.contextIDs == (1, 2, 88)
    assert result.methodIDs == (1, 99)
    assert {(issue.entityType, issue.ID) for issue in result.issues} == {
        ("context", 88), ("method", 99),
    }
    assert result.coverageIssues == []
    assert result.generation == query.version().generation


def test_batch_plan_and_batches_match_full_selection(tmp_path):
    config, repositories = makeDataset(tmp_path)
    experiment = repositories["experiment"].retrieveByID(2)
    experiment.methodID = "None"
    experiment.addRecord(BaseMeasurement("expanded-only", BaseMeasure("signal", 0, "AU"),
                                         gene=BaseGene(contextID=1, partIDs={32})))
    repositories["experiment"].deposit(experiment)
    roots = [7, 3, 3]
    mode = "context-expanded"
    full = PartSelectionExportQuery(config).prepare(roots, mode)
    query = PartSelectionExportQuery(config, SelectionExportLimits(maxSourceRecords=3))
    plan, single = query.begin(roots, mode)
    assert single is None and plan.version == query.version()
    assert plan.expected.parts == (3, 7)
    assert plan.expected.related.experiments == (1, 2, 3, 4)
    assert plan.expected.related.contexts == (1, 2, 88)
    assert plan.expected.related.methods == (1, 99)
    assert plan.experimentEvidence[0].records[0] == (0, "same", 1, 1, ((3, "direct", None), (7, "direct", None)))
    assert plan.experimentEvidence[1].records[-1] == (2, "expanded-only", 1, None, ((3, "context", 1),))
    assert plan.directExpected.experiments == (1, 2, 3, 4)
    batches = [(kind, query.readBatch(roots, mode, plan.version, kind, [ID]))
               for kind, ids in (("parts", plan.expected.parts),
                                 ("experiments", plan.expected.related.experiments),
                                 ("contexts", plan.expected.related.contexts),
                                 ("methods", plan.expected.related.methods))
               for ID in ids]
    for field in ("parts", "experiments", "contexts", "methods"):
        assert [item.ID for kind, batch in batches for item in getattr(batch.details, field)] == [
            item.ID for item in getattr(full, field)]
    rows = [row for _, batch in batches for row in batch.details.recordScope]
    assert rows == full.recordScope
    assert [(row.experimentID, row.recordID, row.recordIndex) for row in rows if row.recordID == "same"] == [
        (1, "same", 1), (3, "same", 1), (4, "same", 1)]
    assert [issue for _, batch in batches for issue in batch.details.issues] == full.issues
    assert [issue for _, batch in batches for issue in batch.details.coverageIssues] == full.coverageIssues


def test_batch_rejects_changed_version_or_unrelated_object(tmp_path):
    config, repositories = makeDataset(tmp_path)
    query = PartSelectionExportQuery(config)
    plan, _ = query.begin([3], "context-expanded")
    for kind, ID in (("experiments", 2), ("contexts", 9), ("methods", 77)):
        with pytest.raises(SelectionBatchOutOfScope):
            query.readBatch([3], "direct", plan.version, kind, [ID])
    assert query.readBatch([3], "context-expanded", plan.version, "experiments", [2]).details.experiments[0].ID == 2
    with pytest.raises(ExportRootUnavailable):
        query.readBatch([3, 11111], "direct", plan.version, "parts", [3])
    with pytest.raises(ExportBudgetExceeded, match="relationship_rows"):
        PartSelectionExportQuery(config, SelectionExportLimits(maxLinks=1)).readBatch(
            [3], "direct", plan.version, "parts", [3])

    repositories["experiment"].deposit(repositories["experiment"].retrieveByID(1))
    assert plan.version.generation != query.version().generation
    with pytest.raises(SelectionVersionChanged):
        query.readBatch([3], "context-expanded", plan.version, "experiments", [2])
    fresh = query.version()
    (tmp_path / "strength-display.json").write_text('{"version":1,"rules":[]}', encoding="utf-8")
    assert fresh.generation == query.version().generation
    with pytest.raises(SelectionVersionChanged):
        query.readBatch([3], "direct", fresh, "parts", [3])


def test_batch_membership_checks_published_counts_and_identifier_types(tmp_path):
    config, _ = makeDataset(tmp_path)
    query = PartSelectionExportQuery(config)
    version = query.version()
    index = tmp_path / ".relationships" / "index.sqlite3"
    with sqlite3.connect(index) as database:
        ordinal, raw = database.execute(
            "SELECT ordinal, payload FROM links WHERE entityType='part' AND entityID='3' AND kind='direct-records' "
            "AND CAST(json_extract(payload, '$.experimentID') AS INTEGER)=1",
        ).fetchone()
        row = json.loads(raw)
        for value in ("0001", 1, "1x", True, 1.0, "0", None):
            row["experimentID"] = value
            database.execute(
                "UPDATE links SET payload=? WHERE entityType='part' AND entityID='3' AND kind='direct-records' "
                "AND ordinal=?", (json.dumps(row), ordinal))
            database.commit()
            if type(value) is int or value == "0001":
                result = query.readBatch([3], "direct", version, "experiments", [1]).details
                assert [record.recordID for record in result.recordScope] == ["same"]
            else:
                with pytest.raises(SelectionBatchOutOfScope):
                    query.readBatch([3], "direct", version, "experiments", [1])
        database.execute("DELETE FROM links WHERE entityType='part' AND entityID='3' AND kind='direct-records' "
                         "AND ordinal=?", (ordinal,))
    with pytest.raises(RelationshipIndexUnavailable):
        query.readBatch([3], "direct", version, "parts", [3])


def test_expansion_is_per_root_and_keeps_every_reason_for_a_shared_record(tmp_path):
    config, repositories = makeDataset(tmp_path)
    experiment = repositories["experiment"].retrieveByID(2)
    experiment.addRecord(BaseMeasurement("expanded-only", BaseMeasure("signal", 0, "AU"),
                                         gene=BaseGene(contextID=1, partIDs={32})))
    repositories["experiment"].deposit(experiment)
    query = PartSelectionExportQuery(config)
    result = query.prepare([7, 3, 3], "context-expanded")
    assert result.rootPartIDs == (3, 7)
    records = {(record.experimentID, record.recordID): record for record in result.recordScope}
    assert len(records) == 7
    assert {(match.rootPartID, match.kind) for match in records[(1, "same")].matches} == {
        (3, "direct"), (7, "direct"),
    }
    added = records[(2, "expanded-only")]
    assert [(match.rootPartID, match.kind, match.contextID) for match in added.matches] == [(3, "context", 1)]
    assert result.expandedAdditions.records == 1
    assert next(x for x in result.experiments if x.ID == 2).records[-1].measure.value == 0


def test_a_valid_empty_selection_does_not_read_unrelated_objects(tmp_path):
    config, _ = makeDataset(tmp_path)
    root = Path(config.staticResource.staticPath)
    (root / "experiment" / "1" / "result.tsv").write_text("unreadable", encoding="utf-8")
    query = PartSelectionExportQuery(config)
    with patch.object(BaseStaticResource, "idList", side_effect=AssertionError("catalog enumeration")):
        selection = query.prepare([32], "direct")
    assert [part.ID for part in selection.parts] == [32]
    assert selection.recordScope == []
    assert selection.coverageIssues == []
    assert selection.issues == []


def test_unreadable_root_prevents_partial_selection(tmp_path):
    config, _ = makeDataset(tmp_path)
    (tmp_path / "part" / "7" / "meta.txt").unlink()
    query = PartSelectionExportQuery(config)
    with pytest.raises(ExportRootUnavailable):
        query.prepare([3, 7], "direct")
    with pytest.raises(ExportRootUnavailable):
        query.prepare([3, 10000], "direct")


def test_scope_budget_stops_before_returning_a_partial_result(tmp_path):
    config, _ = makeDataset(tmp_path)
    query = PartSelectionExportQuery(config, SelectionExportLimits(maxLinks=1))
    with pytest.raises(ExportBudgetExceeded):
        query.prepare([3], "direct")


def test_config_version_changes_without_index_turnover(tmp_path):
    config, _ = makeDataset(tmp_path)
    query = PartSelectionExportQuery(config)
    before = query.version()
    (tmp_path / "strength-display.json").write_text('{"version":1,"rules":[]}', encoding="utf-8")
    middle = query.prepare([32], "direct")
    assert middle.generation == before.generation
    assert middle.strengthPreferences.version == query.version().strengthPreferencesVersion
    assert middle.strengthPreferences.version != before.strengthPreferencesVersion
    (tmp_path / "strength-display.json").write_text("malformed", encoding="utf-8")
    assert middle.strengthPreferences.version != query.version().strengthPreferencesVersion


def test_unknown_legacy_identity_coverage_is_distinct_from_empty_scope(tmp_path):
    config, _ = makeDataset(tmp_path)
    with sqlite3.connect(tmp_path / ".relationships" / "index.sqlite3") as connection:
        connection.execute("DELETE FROM metadata WHERE name='associationSummaryRevision'")
    result = PartSelectionExportQuery(config).prepare([32], "direct")
    assert result.recordScope == []
    assert result.issues == []
    assert [issue.code for issue in result.coverageIssues] == ["identity_coverage_unknown"]


def test_missing_identity_and_literal_index_id_are_distinct(tmp_path):
    config, repositories = makeDataset(tmp_path)
    experiment = repositories["experiment"].retrieveByID(1)
    experiment.records = [
        BaseMeasurement("", BaseMeasure("signal", 1, "AU"), gene=BaseGene(contextID=1, partIDs={3})),
        BaseMeasurement("index-0", BaseMeasure("signal", 2, "AU"), gene=BaseGene(contextID=1, partIDs={3})),
    ]
    repositories["experiment"].deposit(experiment)
    query = PartSelectionExportQuery(config)
    result = query.prepare([3], "direct")
    scope = [record for record in result.recordScope if record.experimentID == 1]
    assert [(row.recordID, row.recordIndex) for row in scope] == [(None, 1), ("index-0", 2)]
    plan, _ = query.begin([3], "direct")
    assert [row[1] for row in plan.experimentEvidence[0].records] == [None, "index-0"]
    assert query.readBatch([3], "direct", plan.version, "experiments", [1]).details.recordScope == scope


def test_duplicate_raw_identity_reports_unverified_record(tmp_path):
    config, _ = makeDataset(tmp_path)
    file = tmp_path / "experiment" / "1" / "result.tsv"
    content = file.read_text()
    file.write_text(content.rstrip("\n") + "\n" + content.splitlines()[1] + "\n")
    result = PartSelectionExportQuery(config).prepare([3], "direct")
    disputed = next(row for row in result.recordScope if row.experimentID == 1)
    assert disputed.recordIndex is None
    assert any(issue.code == "unverified_record" and issue.ID == 1 and issue.recordID == "same"
               for issue in result.coverageIssues)


def test_empty_selected_source_is_local_and_preserves_other_experiment(tmp_path):
    config, _ = makeDataset(tmp_path)
    (tmp_path / "experiment" / "1" / "result.tsv").write_text("")
    result = PartSelectionExportQuery(config).prepare([3], "direct")
    assert [item.ID for item in result.experiments] == [3]
    record = next(row for row in result.recordScope if row.experimentID == 1)
    assert record.recordID == "same" and record.recordIndex is None
    assert any(issue.entityType == "experiment" and issue.ID == 1 and issue.code == "unreadable"
               for issue in result.issues)


def test_unverifiable_structure_is_partial_and_skipped_legacy_file_is_not_billed(tmp_path):
    config, _ = makeDataset(tmp_path)
    leftover = tmp_path / "context" / "1" / "unit.json"
    (leftover.parent / "reference.json").unlink()
    leftover.write_bytes(b" " * 65536)
    query = PartSelectionExportQuery(config, SelectionExportLimits(maxFileBytes=4096))
    result = query.prepare([3], "direct")
    assert next(item for item in result.contexts if item.ID == 1).unit is None
    assert any(issue.entityType == "context" and issue.ID == 1 and issue.code == "unverified_structure"
               for issue in result.coverageIssues)
    batch = query.readBatch([3], "direct", query.version(), "contexts", [1])
    assert batch.structuralContextIDs == {1}
    assert batch.details.coverageIssues == result.coverageIssues


def test_legacy_unknown_method_identity_is_distinct_from_unregistered(tmp_path):
    config, repositories = makeDataset(tmp_path)
    experiment = repositories["experiment"].retrieveByID(1)
    experiment.methodID = "None"
    repositories["experiment"].deposit(experiment)
    result = PartSelectionExportQuery(config).prepare([3], "direct")
    assert result.experiments[0].methodID is None
    assert result.methodIDs == (99,)
    assert result.recordScope[0].recordIndex == 1
    assert any(issue.code == "method_registration_unknown" and issue.ID == 1 for issue in result.issues)


@pytest.mark.parametrize(("limits", "reason"), [
    (SelectionExportLimits(maxFileBytes=16), "source_bytes"),
    (SelectionExportLimits(maxSourceBytes=80), "source_bytes"),
    (SelectionExportLimits(maxSourceRecords=1), "source_records"),
])
def test_selected_input_limits_reject_entire_scope(tmp_path, limits, reason):
    config, _ = makeDataset(tmp_path)
    with pytest.raises(ExportBudgetExceeded, match=reason):
        PartSelectionExportQuery(config, limits).prepare([3], "direct")


def test_empty_root_does_not_recreate_absent_namespaces(tmp_path):
    config, _ = makeDataset(tmp_path)
    (tmp_path / "experiment").rename(tmp_path / "fixture-experiments-hidden")
    result = PartSelectionExportQuery(config).prepare([32], "direct")
    assert result.recordScope == []
    assert not (tmp_path / "experiment").exists()


def test_oversized_csv_field_is_a_selected_experiment_read_failure(tmp_path):
    config, _ = makeDataset(tmp_path)
    path = tmp_path / "experiment" / "1" / "result.tsv"
    path.write_text("ID\tname\nsame\t" + "x" * 132000, encoding="utf-8")
    result = PartSelectionExportQuery(config).prepare([3], "direct")
    assert [item.ID for item in result.experiments] == [3]
    assert any(issue.code == "unreadable" and issue.ID == 1 for issue in result.issues)


def test_shared_distributions_are_budgeted_per_selected_occurrence(tmp_path):
    config, repositories = makeDataset(tmp_path)
    experiment = repositories["experiment"].retrieveByID(2)
    shared = BaseMeasure("signal", MeasureValue(1, DiscreteDistribution([1, 2, 3])), "AU")
    for row in experiment.records:
        row.result = shared
    repositories["experiment"].deposit(experiment)
    with pytest.raises(ExportBudgetExceeded, match="measurement_distribution"):
        PartSelectionExportQuery(config, SelectionExportLimits(maxDistributionEntries=5)).prepare([7], "direct")


def test_shared_condition_text_is_budgeted_before_detail_projection(tmp_path):
    config, repositories = makeDataset(tmp_path)
    experiment = repositories["experiment"].retrieveByID(2)
    environment = BaseEnvironment({BaseMeasure("condition", "shared" * 100, "")})
    for row in experiment.records:
        row.environment = environment
    repositories["experiment"].deposit(experiment)
    with pytest.raises(ExportBudgetExceeded, match="measurement_projection"):
        PartSelectionExportQuery(config, SelectionExportLimits(maxProjectionBytes=4500)).prepare([7], "direct")
