"""Read method source state before the legacy domain reader normalizes empty values."""
from dataclasses import dataclass
import csv
from pathlib import Path
from typing import Callable, Iterator, Literal

from infrastructure.file.Metafile import BaseMetafile


def readSourceName(directory: str) -> str | None:
    """Return a present source's required name, or None when its metadata is absent."""
    filename = Path(directory) / 'meta.txt'
    if not filename.is_file():
        return None
    name = BaseMetafile(str(filename)).get(['name']).get('name')
    if not isinstance(name, str):
        raise ValueError('Source metadata name is missing.')
    return name


def readRecordIdentities(directory: str) -> list[str | None]:
    """Preserve every raw row identity before legacy dictionary conversion."""
    return list(iterRecordIdentities(directory))


def iterRecordIdentities(directory: str) -> Iterator[str | None]:
    """Read raw identities once, with the caller free to stop at a read budget."""
    with (Path(directory) / 'result.tsv').open(newline='') as stream:
        rows = csv.reader(stream, delimiter='\t')
        columns = next(rows, [])
        if columns.count('ID') != 1:
            raise ValueError('Record source ID column is unavailable.')
        position = columns.index('ID')
        for row in rows:
            yield row[position] or None


def readRecordGeneIndex(directory: str, recordIndex: int, recordId: str | None,
                        *, onRow: Callable[[], None] | None = None) -> int | None:
    """Verify all raw identities and read only the selected record's gene reference."""
    with (Path(directory) / 'result.tsv').open(newline='') as stream:
        rows = csv.reader(stream, delimiter='\t')
        columns = next(rows)
        required = ('ID', 'name', 'value', 'unit', 'sample', 'gene', 'environment')
        if len(set(columns)) != len(columns) or any(name not in columns for name in required):
            raise ValueError('Record source columns are invalid.')
        identityColumn, geneColumn = columns.index('ID'), columns.index('gene')
        identities: set[str | None] = set()
        selected: str | None = None
        for position, row in enumerate(rows):
            if onRow is not None:
                onRow()
            if len(row) != len(columns):
                raise ValueError('Record source row shape changed.')
            identity = row[identityColumn] or None
            if identity in identities:
                raise ValueError('Raw record identity or position is ambiguous.')
            identities.add(identity)
            if position == recordIndex:
                if identity != recordId:
                    raise ValueError('Record identity changed.')
                selected = row[geneColumn]
        if selected is None:
            raise ValueError('Record position is no longer present.')
        if selected == 'None':
            return None
        if not selected.isascii() or not selected.isdigit() or len(selected) > 20:
            raise ValueError('Invalid source gene reference.')
        return int(selected)


@dataclass
class ExperimentMetadata:
    name: str
    methodId: int | None
    methodSourceState: Literal['absent', 'null', 'empty', 'zero', 'id', 'unknown']
    indexedMethod: str | None


def readExperimentMetadata(directory: str) -> ExperimentMetadata:
    filename = Path(directory) / 'meta.txt'
    if not filename.is_file():
        raise ValueError('Experiment metadata file is missing.')
    data = BaseMetafile(str(filename)).get(['name', 'methodID'])
    if not isinstance(data.get('name'), str):
        raise ValueError('Experiment metadata name is missing.')
    if 'methodID' not in data:
        return ExperimentMetadata(data['name'], None, 'absent', None)
    raw = data['methodID']
    if raw == '':
        return ExperimentMetadata(data['name'], None, 'empty', None)
    # meta.txt stores scalar values as text, including integer IDs. Its None
    # spelling cannot distinguish a serialized null from literal text.
    if raw == 'None':
        return ExperimentMetadata(data['name'], None, 'unknown', raw)
    if not isinstance(raw, str) or not raw.isascii() or not raw.isdigit() or len(raw) > 20:
        raise ValueError('Invalid method ID in experiment metadata.')
    identity = int(raw)
    return ExperimentMetadata(data['name'], identity, 'zero' if identity == 0 else 'id', raw)


def readExperimentConditionKeys(directory: str, maxFileBytes: int) -> frozenset[str] | None:
    """
    Read declared global and record-level condition field names without scanning result tables.
    Returns None on missing files, size limit violations, or decode/header errors so callers fail open.
    """
    folder = Path(directory)
    globalPath = folder / 'global.tsv'
    envPath = folder / 'environment.tsv'
    try:
        for path in (globalPath, envPath):
            if not path.is_file() or path.stat().st_size > maxFileBytes:
                return None
        keys: set[str] = set()
        with globalPath.open('r', encoding='utf-8', newline='') as stream:
            rows = csv.reader(stream, delimiter='\t')
            header = next(rows, None)
            if not header or len(header) < 2 or header[0] != 'name' or header[1] != 'value':
                return None
            for row in rows:
                if not row or all(cell == '' for cell in row):
                    continue
                if len(row) != len(header):
                    return None
                if row[0]:
                    keys.add(row[0])
        with envPath.open('r', encoding='utf-8', newline='') as stream:
            columns = next(csv.reader(stream, delimiter='\t'), None)
            if columns is None:
                return None
            if columns and columns != ['']:
                if len(columns) % 2 != 0:
                    return None
                for name in columns[0::2]:
                    if name:
                        keys.add(name)
        return frozenset(keys)
    except (OSError, UnicodeError, csv.Error, ValueError):
        return None
