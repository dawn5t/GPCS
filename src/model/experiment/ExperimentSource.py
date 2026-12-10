"""Resolve measurements from their physical source positions."""
from collections.abc import Callable, Iterator
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TypeVar

from infrastructure.database.ExperimentMetadata import readExperimentMetadata
from infrastructure.file.Table import BaseTabularfile
from model.environment.Environment import BaseEnvironment
from model.environment.EnvironmentCollectionFactory import EnvironmentListFactory
from model.environment.EnvironmentFactory import BaseEnvironmentFactory
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureCollection import MeasureList
from .Gene import BaseGene
from .GeneCollectionFatory import GeneListFactory


_SourceValue = TypeVar("_SourceValue")
_TABLE_ERRORS = (OSError, UnicodeError, csv.Error, ValueError, TypeError, IndexError, KeyError,
                 AttributeError, OverflowError, StopIteration, RecursionError)


@dataclass(frozen=True)
class ExperimentSourceRecord:
    position: int
    recordID: str | None
    sampleID: str
    measurementName: str
    sourceUnit: str
    sourceValue: str
    result: BaseMeasure | None
    gene: BaseGene | None
    environment: BaseEnvironment | None
    issues: tuple[str, ...]
    unlinkedGene: bool = False


@dataclass(frozen=True)
class ExperimentSource:
    name: str
    methodID: int | None
    globalEnvironment: BaseEnvironment
    records: list[ExperimentSourceRecord]
    issues: tuple[str, ...]


def _physicalValues(load: Callable[[], list[_SourceValue]]) -> tuple[list[_SourceValue], ...]:
    """
    Compare physical slots with the legacy collection's first-occurrence ordering.
    A bad table supplies no verifiable references of that kind.
    """
    try:
        values = load()
        return values, list(dict.fromkeys(values))
    except _TABLE_ERRORS:
        return [], []


def _resolve(index: str | None, values: tuple[list[_SourceValue], ...]) -> tuple[_SourceValue | None, bool]:
    if index is None or not index.isascii() or not index.isdigit() or len(index) > 20:
        return None, False
    position = int(index)
    physical, collapsed = values
    if position >= len(physical):
        return None, False
    value = physical[position]
    return value, position < len(collapsed) and value is collapsed[position]


def _sameSourceValue(text: str, value: object) -> bool:
    if text == str(value):
        return True
    if type(value) not in (int, float):
        return False
    try:
        return Decimal(text) == Decimal(str(value))
    except InvalidOperation:
        return False


def _resultRows(filename: Path, chargeRow: Callable[[int], None]) -> Iterator[tuple[dict[str, str], bool, bool]]:
    with filename.open(newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        columns = next(rows, [])
        required = {"ID", "name", "value", "unit", "sample", "gene", "environment"}
        if not required.issubset(columns) or len(set(columns)) != len(columns):
            raise ValueError("Invalid measurement columns.")
        hasMeasures = "measure" in columns
        for row in rows:
            chargeRow(1)
            yield dict(zip(columns, row)), hasMeasures, len(row) == len(columns)


def _sourceRecord(position: int, row: dict[str, str], hasMeasures: bool, validShape: bool,
                  genes, environments, measures) -> ExperimentSourceRecord:
    issues = [] if validShape else ["record_shape_invalid"]
    unlinkedGene = validShape and row.get("gene") == "None"
    if unlinkedGene:
        gene = None
    else:
        gene, agreed = _resolve(row.get("gene"), genes)
        if not agreed or gene is None:
            issues.append("source_membership_unverified")

    environment = BaseEnvironment()
    if row.get("environment") != "None":
        environment, agreed = _resolve(row.get("environment"), environments)
        if not agreed:
            issues.append("source_conditions_unverified")

    name, unit, sourceValue = (row.get(field, "") for field in ("name", "unit", "value"))
    if hasMeasures:
        result, agreed = _resolve(row.get("measure"), measures)
        if (not agreed or result is None or name != result.name or unit != str(result.unit)
                or not _sameSourceValue(sourceValue, result.value.value)):
            issues.append("source_measure_unverified")
    elif validShape:
        result = BaseMeasure(name, BaseTabularfile.convertType(sourceValue), unit)
    else:
        result = None
    return ExperimentSourceRecord(position, row.get("ID") or None, row.get("sample", ""), name,
                                  unit, sourceValue, result, gene, environment, tuple(issues), unlinkedGene)


def readExperimentSource(directory: str, chargeRow: Callable[[int], None]) -> ExperimentSource:
    metadata = readExperimentMetadata(directory)
    folder = Path(directory)
    genes = _physicalValues(lambda: GeneListFactory.readSourceGenes(str(folder / "gene.tsv")))
    conditions = _physicalValues(lambda: EnvironmentListFactory.readSourceEnvironments(
        str(folder / "environment.tsv")))
    measures = _physicalValues(lambda: MeasureList.readSourceMeasures((folder / "measure.json").read_text()))
    issues = []
    try:
        globalEnvironment = BaseEnvironmentFactory.createFromLongTableFile(str(folder / "global.tsv"))
    except _TABLE_ERRORS:
        globalEnvironment = BaseEnvironment()
        issues.append("source_global_conditions_unverified")
    records = [
        _sourceRecord(position, row, hasMeasures, validShape, genes, conditions, measures)
        for position, (row, hasMeasures, validShape) in enumerate(_resultRows(folder / "result.tsv", chargeRow))
    ]
    return ExperimentSource(metadata.name, metadata.methodId or None, globalEnvironment, records, tuple(issues))
