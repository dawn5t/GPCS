"""Project candidate strengths from the same verified groups used for manual inspection."""
from contextlib import closing
from csv import Error as CSVError
from dataclasses import asdict
from datetime import date

from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import ExistingStaticResource
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.relationship.PartSelection import PartSelectionIndexReader, SelectionIndexLimitExceeded
from infrastructure.relationship.SelectionRead import ExportBudgetExceeded, SelectionExportLimits, SelectionReadBudget
from infrastructure.relationship.StrengthDefaults import StrengthDefaults
from infrastructure.versioning.Datetime import Date
from model.experiment.ExperimentReader import ExperimentReader
from model.experiment.SampleGroups import PartStrengthCandidate, summarizeGroups


def _groupOrder(group):
    return (group.condition or "", group.contextID or 0, group.measurementName, group.sourceUnit,
            group.referenceSampleIDs, group.backgroundSampleIDs, group.replicateGroup or "",
            tuple((item.name, type(item.value).__name__, str(item.value), item.unit) for item in group.conditions),
            tuple(str(item.value) for item in group.records[0].conditions if item.name == "NormalizationScope"),
            tuple(sorted(record.sampleID for record in group.records)))


def _datePriority(directory):
    value = BaseMetafile(str(directory / "meta.txt")).get(["date"]).get("date")
    # The legacy Date() writer serializes an omitted date as the local epoch day.
    if value == str(Date()):
        return 0
    try:
        return date.fromisoformat(value).toordinal()
    except (TypeError, ValueError):
        return 0


def publishStrengthDefaults(directory, connection, generation, previousGeneration, changes, experimentParts):
    config = BaseDatabaseConfig(str(directory.parent))
    experiments = ExperimentReader(ExistingStaticResource(config, "experiment"))
    index = PartSelectionIndexReader(generation, connection)
    limits = SelectionExportLimits()

    def project(ID, partIDs):
        folder = directory.parent / "experiment" / str(ID)
        if index.experimentMethodID(ID) != 40:
            return
        dated = 0
        try:
            dated = _datePriority(folder)
            budget = SelectionReadBudget(limits)
            budget.checkFiles(str(folder), (experiments.metaFilename, experiments.resultFilename,
                              experiments.geneFilename, experiments.environmentFilename,
                              experiments.globalEnvironmentFilename, experiments.measureFilename))
            source = experiments.retrieveSourceByID(ID, budget.checkSourceRows)
            count = index.experimentRecordCounts((ID,))[ID]
        except (ExportBudgetExceeded, OSError, ValueError, CSVError, TypeError, KeyError, IndexError, StopIteration):
            for partID in partIDs:
                yield partID, dated, None
            return
        for partID in sorted(partIDs):
            try:
                with closing(index.directExperimentRecords(partID, ID, limits.maxLinks)) as records:
                    links = list(records)
                # The read endpoint checks the current method against the dataset's approved fingerprint.
                # Context labels are resolved under the read snapshot so edits take effect immediately.
                result = summarizeGroups(partID, ID, generation, source, links, count, SelectionReadBudget(limits),
                                         None, source.methodID == 40, lambda contextID, budget: (None, None))
            except (SelectionIndexLimitExceeded, ExportBudgetExceeded):
                yield partID, dated, None
                continue
            group = min((group for group in result.groups if group.status == "ready"), key=_groupOrder, default=None)
            if group is None:
                if result.issues or any(group.status == "incomplete" for group in result.groups):
                    yield partID, dated, None
                continue
            candidate = PartStrengthCandidate(ID, source.name, group.id, source.methodID,
                        group.measurementName, group.sourceUnit, group.condition, group.contextID, None, None,
                        group.medium, group.cultureHours, group.mean, group.n, group.conditionConflict, group.conditionInterpreted)
            yield partID, dated, asdict(candidate)

    StrengthDefaults(directory).publish(generation, previousGeneration, changes, experimentParts, project)
