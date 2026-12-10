"""Project candidate strengths from the same verified groups used for manual inspection."""
from contextlib import closing
from csv import Error as CSVError
from dataclasses import asdict
from datetime import date
import json

from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.ExperimentMetadata import readExperimentConditionKeys
from infrastructure.database.StaticResource import ExistingStaticResource
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.relationship.PartSelection import PartSelectionIndexReader, SelectionIndexLimitExceeded
from infrastructure.relationship.SelectionRead import ExportBudgetExceeded, SelectionExportLimits, SelectionReadBudget
from infrastructure.relationship.StrengthDefaults import StrengthDefaults
from infrastructure.versioning.Datetime import Date
from model.experiment.ExperimentReader import ExperimentReader
from model.experiment.SampleGroups import PartStrengthCandidate, summarizeGroups
from model.experiment.SampleProfiles import profileActivationKeys


_MAX_CANDIDATE_JSON_BYTES = 16 * 1024


def _groupOrder(group):
    return (group.condition or "", group.contextID or 0, group.measurementName, group.sourceUnit,
            group.partIDs, group.ruleProfile or "",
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
    activationKeys = frozenset(key.casefold() for key in profileActivationKeys())

    def project(ID, partIDs):
        folder = directory.parent / "experiment" / str(ID)
        declaredKeys = readExperimentConditionKeys(str(folder), limits.maxFileBytes)
        if declaredKeys is not None and not ({key.casefold() for key in declaredKeys} & activationKeys):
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
                # Context labels are resolved under the read snapshot so edits take effect immediately.
                result = summarizeGroups(partID, ID, generation, source, links, count, SelectionReadBudget(limits),
                                         None, True, lambda contextID, budget: (None, None))
            except (SelectionIndexLimitExceeded, ExportBudgetExceeded):
                yield partID, dated, None
                continue
            group = min((group for group in result.groups if group.status == "ready"), key=_groupOrder, default=None)
            if group is None:
                if result.issues or any(group.status == "incomplete" for group in result.groups):
                    yield partID, dated, None
                continue
            candidate = PartStrengthCandidate(
                ID, source.name, group.id, source.methodID,
                group.measurementName, group.sourceUnit, group.condition, group.contextID, None, None,
                group.medium, group.cultureHours, group.mean, group.n,
                group.conditionConflict, group.conditionInterpreted,
                tuple(group.conditions),
            )
            payload = asdict(candidate)
            encodedSize = len(json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8"))
            if encodedSize > _MAX_CANDIDATE_JSON_BYTES:
                yield partID, dated, None
                continue
            yield partID, dated, payload

    StrengthDefaults(directory).publish(generation, previousGeneration, changes, experimentParts, project)
