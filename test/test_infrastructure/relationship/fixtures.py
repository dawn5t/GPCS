"""Tiny, synthetic datasets. Caller must supply a temporary directory."""
from pathlib import Path
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.versioning.Datetime import Date
from infrastructure.database.StaticResource import PartDB, ContextDB, ExperimentDB, MethodDB
from infrastructure.reference.Reference import InternalReference
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.part.Part import BasePart
from model.part.Functionality import BaseFunctionality
from model.part.PartRepository import BasePartRepository
from model.context.Translation import TranslationalContext
from model.context.Unit import BaseUnit, TranslationUnit
from model.context.ContextRepository import BaseContextRepository
from model.experiment.Experiment import BaseExperiment
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.experiment.Measurement import BaseMeasurement
from model.experiment.Gene import BaseGene
from model.quantity.Measure import BaseMeasure
from model.method.Method import BaseMethod
from model.method.Operation import BaseOperation
from model.method.MethodRepository import BaseMethodRepository


def makeDataset(path, indirectCount=2):
    Path(path).mkdir(parents=True, exist_ok=True)
    config = BaseServiceConfig(staticResourcePath=str(path))
    parts = BasePartRepository(PartDB(config.staticResource))
    contexts = BaseContextRepository(ContextDB(config.staticResource))
    experiments = BaseExperimentRepository(ExperimentDB(config.staticResource))
    methods = BaseMethodRepository(MethodDB(config.staticResource))
    for ID in (3, 7, 32):
        parts.deposit(BasePart(ID, BaseFunctionality(), name=f"Part {ID}"))
    methods.deposit(BaseMethod(1, "Measurement documentation", BaseOperation([]), date=Date.fromString("2026-10-14")))
    for ID, partIDs in ((1, [3, 7, 3, 99]), (2, [3]), (9, [])):
        references = ReferenceList([InternalReference(str(value), "part") for value in partIDs])
        child = BaseUnit("Component", references=references)
        unit = TranslationUnit("Container", RBS=child)
        contexts.deposit(TranslationalContext(ID, "Synthetic fixture", unit, f"Context {ID}"))

    def record(ID, context, partIDs, value=1):
        return BaseMeasurement(ID, BaseMeasure("signal", value, "AU"),
                               gene=BaseGene(contextID=context, partIDs=set(partIDs)))

    data = [
        (1, 1, [record("same", 1, [3, 7]), record("other", 2, [7])]),
        (2, 1, [record(str(index + 1), 1, [7], index + 1)
                for index in range(indirectCount)]),
        (3, 99, [record("same", 88, [3, 99])]),
        (4, 1, [record("same", 2, [7])]),
    ]
    for ID, methodID, records in data:
        experiment = BaseExperiment(ID, name=f"Experiment {ID}", methodID=methodID, date=Date.fromString("2026-10-14"))
        experiment.records = records
        experiments.deposit(experiment)
    return config, {"part": parts, "context": contexts,
                    "experiment": experiments, "method": methods}
