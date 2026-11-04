"""Content-v1 identity of response-shaped measurements, not scientific IDs."""
from collections.abc import Mapping
from decimal import Decimal
import hashlib
import json
import math


def _canonical(value):
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise TypeError('Only string object keys are supported')
        return ['object', [[key, _canonical(value[key])] for key in sorted(value)]]
    if isinstance(value, (list, tuple)):
        return ['array', [_canonical(item) for item in value]]
    if type(value) in (int, float):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError('Non-finite number')
        number = format(Decimal(str(value)), 'f')
        if '.' in number:
            number = number.rstrip('0').rstrip('.')
        if Decimal(number) == 0:
            number = '0'
        return ['number', number]
    if value is None or type(value) in (str, bool):
        return [type(value).__name__, value]
    raise TypeError('Unsupported content type')


def encodeCanonicalContent(value) -> str:
    """Encode the existing content-v1 canonical form for hashing and comparison."""
    return json.dumps(_canonical(value), sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False)


def measurementIdentity(partID: int, record: Mapping) -> str:
    """Stable across list/dictionary order; includes supplied provenance.

    Environment ordering is immaterial. Distribution sample ordering remains
    part of the content. Duplicate records intentionally receive the same ID.
    """
    content = {'partID': partID, 'measure': record['measure'],
               'environment': sorted(record.get('environment') or [], key=encodeCanonicalContent),
               'referenceID': record.get('referenceID'),
               'calibrationID': record.get('calibrationID')}
    for key in ('methodID', 'provenance'):
        if key in record:
            content[key] = record[key]
    digest = hashlib.sha256(encodeCanonicalContent(content).encode('utf-8')).hexdigest()
    return 'content-v1:' + digest
