"""Server-owned display preferences, independent of scientific certification.

The optional static-root/strength-display.json is read only. Content identities
are hashes of the detail payload, not persisted database or scientific IDs.
"""
from collections.abc import Mapping, Sequence
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re


MAX_CONFIG_BYTES = 1024 * 1024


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


def _encoded(value) -> str:
    return json.dumps(_canonical(value), sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False)


def measurementIdentity(partID: int, record: Mapping) -> str:
    """Stable across list/dictionary order; includes supplied provenance.

    Environment ordering is immaterial. Distribution sample ordering remains
    part of the content. Duplicate records intentionally receive the same ID.
    """
    content = {'partID': partID, 'measure': record['measure'],
               'environment': sorted(record.get('environment') or [], key=_encoded),
               'referenceID': record.get('referenceID'),
               'calibrationID': record.get('calibrationID')}
    for key in ('methodID', 'provenance'):
        if key in record:
            content[key] = record[key]
    digest = hashlib.sha256(_encoded(content).encode('utf-8')).hexdigest()
    return 'content-v1:' + digest


def _keys(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError('Invalid schema')


def _integer(value):
    return type(value) is int


def _environment(conditions):
    if not isinstance(conditions, list):
        raise ValueError('Invalid environment')
    names = set()
    for condition in conditions:
        _keys(condition, ('name', 'value', 'unit'))
        if (not isinstance(condition['name'], str) or not condition['name']
                or condition['name'] in names
                or not isinstance(condition['unit'], str)
                or type(condition['value']) not in (str, int, float)):
            raise ValueError('Invalid condition')
        names.add(condition['name'])
    return tuple(sorted(_encoded(condition) for condition in conditions))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError('Non-finite JSON number')


def _validate(config):
    _keys(config, ('version', 'rules'))
    if type(config['version']) is not int or config['version'] != 1:
        raise ValueError('Invalid version')
    if not isinstance(config['rules'], list):
        raise ValueError('Invalid rules')
    ids = set()
    for rule in config['rules']:
        _keys(rule, ('id', 'enabled', 'part', 'match'))
        if (not isinstance(rule['id'], str) or not rule['id']
                or rule['id'] in ids or type(rule['enabled']) is not bool):
            raise ValueError('Invalid rule')
        ids.add(rule['id'])
        part = rule['part']
        _keys(part, ('ID', 'name', 'sequenceSha256'))
        if (not _integer(part['ID']) or not isinstance(part['name'], str)
                or not part['name'] or not isinstance(part['sequenceSha256'], str)
                or re.fullmatch(r'[0-9a-fA-F]{64}', part['sequenceSha256']) is None):
            raise ValueError('Invalid part')
        match = rule['match']
        _keys(match, ('unit', 'referenceID', 'environment'))
        if (not isinstance(match['unit'], str)
                or (match['referenceID'] is not None and not _integer(match['referenceID']))):
            raise ValueError('Invalid match')
        _environment(match['environment'])


def _decision(status, ruleID=None, measurementID=None):
    return {'version': 1, 'status': status, 'ruleID': ruleID,
            'measurementID': measurementID}


def resolveStrengthDisplayDefault(staticPath: str, partID: int, partName: str,
                                  sequence: str, strengths: Sequence[Mapping]) -> dict:
    """Resolve only this Part's supplied measurements; never scan or write data.

    An enabled rule targets a Part ID. Changed name/hash means a missing match,
    and competing rules for that ID are ambiguous. Invalid files fail closed
    without leaking paths or parse errors into detail responses.
    """
    try:
        with (Path(staticPath) / 'strength-display.json').open('rb') as stream:
            payload = stream.read(MAX_CONFIG_BYTES + 1)
        if len(payload) > MAX_CONFIG_BYTES:
            return _decision('invalid')
        config = json.loads(payload.decode('utf-8'), object_pairs_hook=_unique_object,
                            parse_constant=_reject_constant)
        _validate(config)
    except FileNotFoundError:
        return _decision('unconfigured')
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError):
        return _decision('invalid')

    rules = [rule for rule in config['rules']
             if rule['enabled'] and rule['part']['ID'] == partID]
    if not rules:
        return _decision('unconfigured')
    if len(rules) != 1:
        return _decision('ambiguous')
    rule = rules[0]
    expectedPart = rule['part']
    if (expectedPart['name'] != partName
            or expectedPart['sequenceSha256'].lower()
            != hashlib.sha256(sequence.encode('utf-8')).hexdigest()):
        return _decision('missing', rule['id'])
    match = rule['match']
    expectedEnvironment = _environment(match['environment'])
    candidates = []
    for record in strengths:
        try:
            value = record['measure']['value']
            if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
                continue
            # API conditions can carry optional distribution fields. Match the
            # explicit rule fields, while identity retains the full content.
            environment = [{key: condition[key] for key in ('name', 'value', 'unit')}
                           for condition in record.get('environment', [])]
            if (record['measure']['unit'] == match['unit']
                    and record.get('referenceID') == match['referenceID']
                    and _environment(environment) == expectedEnvironment):
                candidates.append(measurementIdentity(partID, record))
        except (KeyError, TypeError, ValueError, RecursionError):
            continue
    if len(candidates) == 1:
        return _decision('selected', rule['id'], candidates[0])
    return _decision('ambiguous' if candidates else 'missing', rule['id'])
