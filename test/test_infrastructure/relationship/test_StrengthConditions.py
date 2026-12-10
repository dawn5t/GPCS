import pytest

from model.quantity.Measure import BaseMeasure
from test_infrastructure.relationship.test_PartSampleStatistics import makeStatisticsDataset, sampleQuery


@pytest.mark.parametrize(("label", "medium", "hours", "expected"), [
    ("SC-Gal_16h", None, None, ("SC-Gal", 16, False)),
    ("SC-Eth/Glu 0.2%_16h", None, None, ("SC-Eth/Glu 0.2%", 16, False)),
    ("SC-Gly/Glu1%_16h", None, None, ("SC-Gly/Glu 1%", 16, False)),
    ("SD>SC-Gal_16h", None, None, ("SD-All → SC-Gal", 16, False)),
    ("SD>SC-Gal_40h", None, None, ("SD-All → SC-Gal", 40, False)),
    ("unmapped_16h", None, None, (None, None, False)),
    ("unmapped_16h", "registered medium", 8, ("registered medium", 8, False)),
    ("SC-Gal_16h", "different medium", 8, ("different medium", 8, True)),
])
def test_sample_condition_display_uses_registered_fields_and_verified_labels(tmp_path, label, medium, hours, expected):
    config, repos = makeStatisticsDataset(tmp_path)
    experiment = repos["experiment"].retrieveByID(1)
    fields = experiment.globalEnvironment.conditions
    fields.difference_update([field for field in fields if field.name == "Condition"])
    fields.add(BaseMeasure("Condition", label, ""))
    if medium is not None:
        fields.add(BaseMeasure("medium", medium, ""))
    if hours is not None:
        fields.add(BaseMeasure("time", hours, "h"))
    repos["experiment"].deposit(experiment)
    query = sampleQuery(config)
    default = query.default(3)
    group, = query.read(3, 1, default.generation).groups
    for source in (group, default.candidate):
        assert source.condition == label
        assert (source.medium, source.cultureHours, source.conditionConflict) == expected
