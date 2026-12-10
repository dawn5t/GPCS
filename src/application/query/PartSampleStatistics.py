"""Read comparable, source-backed sample groups for one part and experiment."""
from contextlib import closing
from csv import Error as CSVError
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from typing import Literal

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExistingStaticResource
from infrastructure.relationship.StrengthDefaults import StrengthDefaults
from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable
from infrastructure.relationship.PartSelection import (
    IndexedExperimentRecord, SelectionIndexLimitExceeded, SelectionRootNotFound,
    partSelectionSnapshot,
)
from model.context.ContextException import ContextNotFoundException, ContextTypeUnsupportedException
from model.context.ContextRepository import BaseContextRepository
from model.experiment.ExperimentException import ExperimentNotFoundException
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.experiment.ExperimentSource import ExperimentSource
from model.method.MethodException import MethodNotFoundException
from model.method.MethodRepository import BaseMethodRepository
from model.experiment.SampleGroups import (
    PartSampleStatistics, PartStrengthCandidate, SampleStatisticsGroup, SampleStatisticsRecord,
    SampleStatisticsIssue, SampleStatisticsCondition, summarizeGroups,
)
from model.experiment.SampleProfiles import SAMPLE_STATISTICS_RULE_VERSION, isFiniteNumber
from .SelectionRead import ExportBudgetExceeded, SelectionExportLimits, SelectionReadBudget


_READ_ERRORS = (OSError, UnicodeError, CSVError, ValueError, TypeError, KeyError,
                IndexError, OverflowError, StopIteration, AttributeError, RecursionError)


class SampleStatisticsSourceChanged(ValueError):
    pass


class SampleStatisticsScopeUnavailable(ValueError):
    pass


@dataclass(frozen=True)
class SampleStatisticsRule:
    methodFingerprint: str


@dataclass(frozen=True)
class PartSampleDefault:
    partID: int
    generation: str
    status: Literal["ready", "empty", "incomplete"]
    candidate: PartStrengthCandidate | None
    hasExperiments: bool


def sampleStatisticsMethodFingerprint(method) -> str:
    """Identify the ordered operation titles and descriptions of a stored method."""
    payload = [[step.name, step.description] for step in method.operation.steps]
    return sha256(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


class PartSampleStatisticsQuery:
    def __init__(self, config: BaseServiceConfig, limits: SelectionExportLimits | None = None,
                 rule: SampleStatisticsRule | None = None):
        static = config.staticResource
        self.index = RelationshipIndex(static)
        self.parts = ExistingStaticResource(static, "part")
        self.experiments = BaseExperimentRepository(ExistingStaticResource(static, "experiment"))
        self.contexts = BaseContextRepository(ExistingStaticResource(static, "context"))
        self.methods = BaseMethodRepository(ExistingStaticResource(static, "method"))
        self.limits = limits or SelectionExportLimits()
        self.rule = rule

    def default(self, partID: int) -> PartSampleDefault:
        """Read the published candidate under the same lock as its source generation."""
        if type(partID) is not int or partID <= 0:
            raise ValueError("A positive part identity is required.")
        budget = SelectionReadBudget(self.limits)
        with partSelectionSnapshot(self.index) as index:
            if not self.parts.exists(partID):
                raise SampleStatisticsScopeUnavailable("Part is unavailable.")
            try:
                hasExperiments = index.hasDirectExperiments(partID)
            except SelectionRootNotFound as error:
                raise SampleStatisticsScopeUnavailable("Part is outside the published scope.") from error
            if not hasExperiments:
                return PartSampleDefault(partID, index.generation, "empty", None, hasExperiments)
            status, payload = StrengthDefaults(self.index.directory).read(index.generation, partID)
            candidate = self._candidate(payload) if payload is not None else None
            if candidate:
                name, host = self._context(candidate.contextID, budget)
                candidate = replace(candidate, contextName=name, host=host)
            return PartSampleDefault(partID, index.generation, status, candidate, hasExperiments)

    def version(self, partID: int, experimentID: int) -> str:
        """Confirm direct scope under the current generation without parsing source rows."""
        self._validateIDs(partID, experimentID)
        with partSelectionSnapshot(self.index) as index:
            self._directRecords(index, partID, experimentID, firstOnly=True)
            return index.generation

    def read(self, partID: int, experimentID: int, generation: str) -> PartSampleStatistics:
        self._validateIDs(partID, experimentID)
        if not isinstance(generation, str) or not generation:
            raise ValueError("A dataset generation is required.")
        budget = SelectionReadBudget(self.limits)
        with partSelectionSnapshot(self.index) as index:
            if generation != index.generation:
                raise SampleStatisticsSourceChanged("Dataset generation changed.")
            links = self._directRecords(index, partID, experimentID)
            indexedCount = index.experimentRecordCounts((experimentID,)).get(experimentID, 0)
            if indexedCount > self.limits.maxSourceRecords:
                raise ExportBudgetExceeded("source_records")
            source = self._readSource(experimentID, budget)
            if source is None:
                return PartSampleStatistics(partID, experimentID, None, index.generation, None, None,
                                            [], [SampleStatisticsIssue("source_experiment_unreadable")])
            return self._summarize(partID, experimentID, index.generation, source, links, indexedCount, budget)

    @staticmethod
    def _validateIDs(partID, experimentID) -> None:
        if any(type(ID) is not int or ID <= 0 for ID in (partID, experimentID)):
            raise ValueError("Part and experiment identities must be positive integers.")

    def _directRecords(self, index, partID, experimentID, *, firstOnly=False) -> list[IndexedExperimentRecord]:
        if not self.parts.exists(partID) or not self.experiments.exists(experimentID):
            raise SampleStatisticsScopeUnavailable("Part or experiment is unavailable.")
        try:
            with closing(index.directExperimentRecords(partID, experimentID, self.limits.maxLinks,
                                                       firstOnly=firstOnly)) as records:
                links = list(records)
        except SelectionRootNotFound as error:
            raise SampleStatisticsScopeUnavailable("Part is outside the published scope.") from error
        except SelectionIndexLimitExceeded as error:
            raise ExportBudgetExceeded(str(error)) from error
        if not links:
            raise SampleStatisticsScopeUnavailable("Experiment is not directly linked to the part.")
        return links

    def _readSource(self, experimentID, budget) -> ExperimentSource | None:
        repo = self.experiments
        directory = repo.database.dataDirectory(experimentID)
        try:
            budget.checkFiles(directory, (repo.metaFilename, repo.resultFilename, repo.geneFilename,
                                         repo.environmentFilename, repo.globalEnvironmentFilename,
                                         repo.measureFilename))
            return repo.retrieveSourceByID(experimentID, budget.checkSourceRows)
        except ExportBudgetExceeded:
            raise
        except (*_READ_ERRORS, ExperimentNotFoundException):
            return None

    def _methodFingerprint(self, methodID, budget) -> str | None:
        if methodID is None or not self.methods.exists(methodID):
            return None
        repo = self.methods
        directory = repo.database.dataDirectory(methodID)
        try:
            budget.checkFiles(directory, (repo.metaFilename, repo.operationFilename, repo.referenceFilename))
            return sampleStatisticsMethodFingerprint(repo.retrieveByID(methodID))
        except ExportBudgetExceeded:
            raise
        except (*_READ_ERRORS, MethodNotFoundException):
            return None

    def _context(self, contextID, budget) -> tuple[str | None, str | None]:
        if contextID is None or not self.contexts.exists(contextID):
            return None, None
        repo = self.contexts
        directory = repo.database.dataDirectory(contextID)
        try:
            names = ((repo.metaFilename, repo.unitFilename, repo.referenceFilename)
                     if repo.hasUnitFiles(directory) else (repo.metaFilename,))
            budget.checkFiles(directory, names)
            context = repo.retrieveByID(contextID)
            return context.name, context.host
        except ExportBudgetExceeded:
            raise
        except (*_READ_ERRORS, ContextNotFoundException, ContextTypeUnsupportedException):
            return None, None

    @staticmethod
    def _candidate(payload) -> PartStrengthCandidate:
        if not isinstance(payload, dict):
            raise RelationshipIndexUnavailable("Strength defaults payload is invalid.")
        rawConditions = payload.get("conditions", ())
        if not isinstance(rawConditions, (list, tuple)):
            raise RelationshipIndexUnavailable("Strength defaults conditions payload is invalid.")
        conditions_list = []
        for item in rawConditions:
            if not isinstance(item, dict):
                raise RelationshipIndexUnavailable("Strength defaults conditions item is invalid.")
            name = item.get("name")
            value = item.get("value")
            unit = item.get("unit")
            if not isinstance(name, str) or not isinstance(unit, str):
                raise RelationshipIndexUnavailable("Strength defaults condition field types are invalid.")
            if value is not None and not isinstance(value, (str, bool)) and not isFiniteNumber(value):
                raise RelationshipIndexUnavailable("Strength defaults condition value is invalid.")
            conditions_list.append(SampleStatisticsCondition(name, value, unit))
        try:
            data = {**payload, "conditions": tuple(conditions_list)}
            candidate = PartStrengthCandidate(**data)
        except (TypeError, KeyError) as error:
            raise RelationshipIndexUnavailable("Strength defaults payload is invalid.") from error
        if (type(candidate.experimentID) is not int
                or not isinstance(candidate.experimentName, str)
                or not isinstance(candidate.groupID, str)
                or (candidate.methodID is not None and type(candidate.methodID) is not int)
                or not isinstance(candidate.measurementName, str)
                or not isinstance(candidate.sourceUnit, str)
                or (candidate.condition is not None and not isinstance(candidate.condition, str))
                or (candidate.contextID is not None and type(candidate.contextID) is not int)
                or (candidate.contextName is not None and not isinstance(candidate.contextName, str))
                or (candidate.host is not None and not isinstance(candidate.host, str))
                or (candidate.medium is not None and not isinstance(candidate.medium, str))
                or (candidate.cultureHours is not None and type(candidate.cultureHours) is not int)
                or not isFiniteNumber(candidate.mean)
                or type(candidate.n) is not int or candidate.n <= 0
                or type(candidate.conditionConflict) is not bool
                or type(candidate.conditionInterpreted) is not bool):
            raise RelationshipIndexUnavailable("Strength defaults payload field types are invalid.")
        return candidate

    def _summarize(self, partID, experimentID, generation, source, links, indexedCount, budget):
        methodFingerprint = self._methodFingerprint(source.methodID, budget)
        return summarizeGroups(partID, experimentID, generation, source, links, indexedCount, budget,
                               methodFingerprint, True, self._context)
