from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from infrastructure.database.ExperimentMetadata import iterRecordIdentities


class ExportBudgetExceeded(ValueError):
    pass


@dataclass(frozen=True)
class SelectionExportLimits:
    maxLinks: int = 100_000
    maxSourceRecords: int = 100_000
    maxFileBytes: int = 32 * 1024**2
    maxSourceBytes: int = 128 * 1024**2
    maxDistributionEntries: int = 250_000
    maxProjectionBytes: int = 32 * 1024**2
    readSeconds: float = 10


class SelectionReadBudget:
    def __init__(self, limits: SelectionExportLimits):
        self.limits = limits
        self.deadline = monotonic() + limits.readSeconds
        self.bytes = 0
        self.records = 0
        self.distributionEntries = 0
        self.projectionBytes = 0

    def checkTime(self) -> None:
        if monotonic() > self.deadline:
            raise ExportBudgetExceeded("read_deadline")

    def checkFiles(self, directory: str, names: tuple[str, ...]) -> None:
        self.checkTime()
        folder = Path(directory)
        for name in names:
            try:
                size = (folder / name).stat().st_size
            except FileNotFoundError:
                continue
            self.bytes += size
            if size > self.limits.maxFileBytes or self.bytes > self.limits.maxSourceBytes:
                raise ExportBudgetExceeded("source_bytes")

    def checkSourceRows(self, number: int) -> None:
        self.records += number
        if self.records > self.limits.maxSourceRecords:
            raise ExportBudgetExceeded("source_records")
        self.checkTime()

    def readIdentities(self, directory: str) -> list[str | None]:
        identities = []
        with closing(iterRecordIdentities(directory)) as rows:
            for identity in rows:
                self.checkSourceRows(1)
                identities.append(identity)
        self.checkTime()
        return identities

    def checkProjection(self, size: int, distributionEntries: int = 0) -> None:
        self.distributionEntries += distributionEntries
        self.projectionBytes += size
        if self.distributionEntries > self.limits.maxDistributionEntries:
            raise ExportBudgetExceeded("measurement_distribution")
        if self.projectionBytes > self.limits.maxProjectionBytes:
            raise ExportBudgetExceeded("measurement_projection")

    def checkMeasureProjection(self, experiment, selected, *, repeatGlobal=False) -> None:
        # Shared domain objects may occur many times in query output.
        sizes = {}

        def charge(measure):
            identity = id(measure)
            if identity not in sizes:
                value = measure.value.value
                width = 96 + 4 * (len(measure.name) + len(str(measure.unit)))
                if isinstance(value, str):
                    width += 4 * len(value)
                distribution = measure.value.distribution
                points = 0 if distribution is None else len(distribution.values())
                sizes[identity] = (width + 32 * points, points)
            self.checkProjection(*sizes[identity])

        for measure in experiment.globalEnvironment:
            charge(measure)
        for record in selected:
            self.checkTime()
            charge(record.result)
            for measure in record.environment:
                charge(measure)
            if repeatGlobal:
                for measure in experiment.globalEnvironment:
                    charge(measure)
        self.checkTime()
