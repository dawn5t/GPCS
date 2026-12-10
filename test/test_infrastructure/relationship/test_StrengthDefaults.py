"""Exercise persisted strength defaults through repositories and their public read queries."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy

import pytest

from application.maintenance.RelationshipBatch import relationshipBatch
from application.maintenance.RebuildRelationships import rebuildRelationships
from application.query.PartSampleStatistics import PartSampleStatisticsQuery, SampleStatisticsSourceChanged
from application.query.StrengthDisplay import selectStrengthMeasurement
from infrastructure.relationship.Index import RelationshipIndexUnavailable
from infrastructure.versioning.Datetime import Date
from model.experiment.Gene import BaseGene
from model.method.Operation import BaseOperatingStep, BaseOperation
from model.part.Functionality import BaseFunctionality
from model.part.Part import BasePart
from model.quantity.Measure import BaseMeasure
from test_infrastructure.relationship.test_PartSampleStatistics import makeStatisticsDataset, sampleQuery, setCondition


def test_new_parts_find_sole_verified_experiment_beyond_first_page(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    first, second = 311, 312
    for ID in (first, second):
        repos["part"].deposit(BasePart(ID, BaseFunctionality(), f"New {ID}"))
        outcome = sampleQuery(config).default(ID)
        assert (outcome.status, outcome.hasExperiments) == ("empty", False)
    attribute = {"measure": {"name": "strength", "value": 0, "unit": "AU"}, "environment": [],
                 "referenceID": None, "calibrationID": None}
    assert selectStrengthMeasurement(str(tmp_path), first, "New 311", "", [attribute]).index == 0
    raw = repos["experiment"].retrieveByID(3)
    with relationshipBatch(config):
        for ID in range(50, 71):
            raw.ID = ID
            raw.records[0].gene = BaseGene(contextID=1, partIDs={first, second})
            repos["experiment"].deposit(raw)
    assert sampleQuery(config).default(first).hasExperiments
    assert sampleQuery(config).default(first).status == "empty"
    exp = repos["experiment"].retrieveByID(1)
    template = exp.records[0]
    exp.ID = 100
    exp.records = []
    for ID in (first, second):
        row = deepcopy(template)
        row.ID = f"sample-{ID}"
        row.result = BaseMeasure("RPU", 2, "")
        row.gene = BaseGene(contextID=1, partIDs={ID})
        exp.records.append(row)
    repos["experiment"].deposit(exp)
    for ID in (first, second):
        query = sampleQuery(config)
        result = query.default(ID)
        assert result.hasExperiments and result.status == "ready"
        candidate = result.candidate
        assert (candidate.experimentID, candidate.mean, candidate.n) == (100, 2, 1)
        group, = query.read(ID, 100, result.generation).groups
        assert (candidate.groupID, candidate.sourceUnit, group.sd) == (group.id, group.sourceUnit, None)


def test_latest_dated_experiment_and_stable_group_win_independent_of_value_and_order(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    with relationshipBatch(config):
        for ID, day in ((14, None), (10, "2026-10-14"), (11, "2026-10-14")):
            exp.ID = ID
            exp.date = Date.fromString(day) if day else Date()
            for record in exp.records:
                record.result = BaseMeasure("RPU", 1000 if ID == 14 else (40 if ID == 10 else 0), "")
            repos["experiment"].deposit(exp)
    exp = repos["experiment"].retrieveByID(11)
    for record, group in zip(exp.records, ("z", "a")):
        setCondition(record, "ReferenceSampleIDs", f"{group}1;{group}2;{group}3")
    for order in (exp.records, list(reversed(exp.records))):
        exp.records = order
        repos["experiment"].deposit(exp)
        query = sampleQuery(config)
        outcome = query.default(3)
        candidate = outcome.candidate
        assert (candidate.experimentID, candidate.mean, candidate.n) == (11, 0, 1)
        groups = query.read(3, 11, outcome.generation).groups
        assert len(groups) == 2
        chosen, = [group for group in groups if group.id == candidate.groupID]
        assert chosen.referenceSampleIDs == ("a1", "a2", "a3")
        assert chosen.sd is None


def test_unlabelled_group_requires_recorded_comparable_conditions(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    exp = repos["experiment"].retrieveByID(1)
    fields = exp.globalEnvironment.conditions
    fields.difference_update([field for field in fields if field.name == "Condition"])
    repos["experiment"].deposit(exp)
    assert sampleQuery(config).default(3).candidate is None
    fields.update([BaseMeasure("medium", "Synthetic medium", ""), BaseMeasure("time", 2, "h")])
    repos["experiment"].deposit(exp)
    query = sampleQuery(config)
    result = query.default(3)
    group, = query.read(3, 1, result.generation).groups
    assert (result.candidate.condition, result.candidate.medium, group.mean) == (None, "Synthetic medium", 1)


def test_default_recovers_from_index_failure_updates_changed_membership_and_deletion(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    query = sampleQuery(config)
    old = query.default(3)
    dbfile = tmp_path / ".relationships" / "strength-defaults.sqlite3"
    exp = repos["experiment"].retrieveByID(1)
    for record in exp.records:
        record.gene = BaseGene(contextID=1, partIDs={7})
    with closing(sqlite3.connect(dbfile)) as held:
        held.execute("BEGIN IMMEDIATE")
        repos["experiment"].deposit(exp)
        with pytest.raises(RelationshipIndexUnavailable):
            query.default(3)
        assert query.version(7, 1) != old.generation
        held.rollback()
    # A later unrelated mutation must repair the missed publication.
    part = repos["part"].retrieveByID(32)
    repos["part"].deposit(part)
    assert sampleQuery(config).default(3).status == "empty"
    assert sampleQuery(config).default(7).candidate.mean == 1
    assert PartSampleStatisticsQuery(config).default(7).candidate.mean == 1
    with pytest.raises(SampleStatisticsSourceChanged):
        query.read(7, 1, old.generation)
    dbfile.write_bytes(b"invalid derived database")
    with pytest.raises(RelationshipIndexUnavailable):
        query.default(7)
    assert rebuildRelationships(config)["status"] == "ready"
    with ThreadPoolExecutor(max_workers=3) as pool:
        outcomes = list(pool.map(lambda _: sampleQuery(config).default(7), range(6)))
    assert all(item == outcomes[0] and item.candidate.n == 2 for item in outcomes)
    repos["experiment"].discard(1)
    assert sampleQuery(config).default(7).candidate is None


def test_newer_unverified_group_does_not_hide_ready_and_method_change_revokes_summary(tmp_path):
    config, repos = makeStatisticsDataset(tmp_path)
    valid = repos["experiment"].retrieveByID(1)
    newer = deepcopy(valid)
    newer.ID = 117
    newer.date = Date.fromString("2026-11-30")
    setCondition(newer.records[0], "ReferenceSampleIDs", None)
    repos["experiment"].deposit(newer)
    query = sampleQuery(config)
    result = query.default(3)
    assert result.candidate.experimentID == 1
    context = repos["context"].retrieveByID(1)
    context.host = "Updated fixture host"
    repos["context"].deposit(context)
    assert query.default(3).candidate.host == context.host
    method = repos["method"].retrieveByID(40)
    method.operation = BaseOperation([BaseOperatingStep("Revision", "A different documented operation")])
    repos["method"].deposit(method)
    revised = query.default(3)
    assert revised.status == "ready" and revised.candidate.experimentID == 1
    method.operation = BaseOperation([])
    repos["method"].deposit(method)
    assert query.default(3).candidate.experimentID == 1
    repos["experiment"].discard(1)
    unverified = query.default(3)
    assert unverified.status == "incomplete" and unverified.candidate is None
