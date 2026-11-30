"""
Server-owned display preferences, independent of scientific certification.

The optional static-root/strength-display.json is read only. Content identities
are hashes of the detail payload, not persisted database or scientific IDs.
"""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
from .MeasurementIdentity import measurementIdentity, encodeCanonicalContent


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError('Non-finite JSON number')


def _decision(status, ruleID=None, measurementID=None):
    return {'version': 1, 'status': status, 'ruleID': ruleID,
            'measurementID': measurementID}


@dataclass
class StrengthSelection:
    """One decision and a position in the supplied eligible response records."""
    default: dict
    selectionOutcome: str
    index: int | None
    measurementIDs: list[str | None]


class StrengthDisplayPreferences:
    """
    One validated configuration read, owned by a request or explicit caller.

    Methods reuse this read even if the file changes. Construct a new instance
    for the next request; there is no process-wide cache or mutable config output.
    """
    # Engineering cap for one local preferences file, not a dataset-size limit.
    # Read one extra byte to distinguish a valid 1 MiB file from an oversized one.
    MAX_CONFIG_BYTES = 1024 * 1024

    def __init__(self, staticPath: str, *, versioned: bool = False):
        self._config, self._status, self.version = self._readConfig(staticPath, versioned)

    def _readConfig(self, staticPath: str, versioned: bool):
        version = 'invalid' if versioned else None
        try:
            with (Path(staticPath) / 'strength-display.json').open('rb') as stream:
                payload = stream.read(self.MAX_CONFIG_BYTES + 1)
            if len(payload) > self.MAX_CONFIG_BYTES:
                return None, 'invalid', version
            if versioned:
                version = hashlib.sha256(payload).hexdigest()
            config = json.loads(payload.decode('utf-8'), object_pairs_hook=_unique_object,
                                parse_constant=_reject_constant)
            self._validateConfig(config)
        except FileNotFoundError:
            return None, 'unconfigured', 'unconfigured' if versioned else None
        except (OSError, UnicodeError, ValueError, TypeError, RecursionError):
            return None, 'invalid', version

        return config, None, version

    def _validateConfig(self, config):
        self._checkKeys(config, ('version', 'rules'))
        if type(config['version']) is not int or config['version'] != 1:
            raise ValueError('Invalid version')
        if not isinstance(config['rules'], list):
            raise ValueError('Invalid rules')
        ids = set()
        for rule in config['rules']:
            self._checkKeys(rule, ('id', 'enabled', 'part', 'match'))
            if (not isinstance(rule['id'], str) or not rule['id']
                    or rule['id'] in ids or type(rule['enabled']) is not bool):
                raise ValueError('Invalid rule')
            ids.add(rule['id'])
            part = rule['part']
            self._checkKeys(part, ('ID', 'name', 'sequenceSha256'))
            if (type(part['ID']) is not int or not isinstance(part['name'], str)
                    or not part['name'] or not isinstance(part['sequenceSha256'], str)
                    or re.fullmatch(r'[0-9a-fA-F]{64}', part['sequenceSha256']) is None):
                raise ValueError('Invalid part')
            match = rule['match']
            self._checkKeys(match, ('unit', 'referenceID', 'environment'))
            if (not isinstance(match['unit'], str)
                    or (match['referenceID'] is not None and type(match['referenceID']) is not int)):
                raise ValueError('Invalid match')
            self._environmentIdentity(match['environment'])

    def _checkKeys(self, value, expected):
        if not isinstance(value, dict) or set(value) != set(expected):
            raise ValueError('Invalid schema')

    def _environmentIdentity(self, conditions):
        if not isinstance(conditions, list):
            raise ValueError('Invalid environment')
        names = set()
        for condition in conditions:
            self._checkKeys(condition, ('name', 'value', 'unit'))
            if (not isinstance(condition['name'], str) or not condition['name']
                    or condition['name'] in names
                    or not isinstance(condition['unit'], str)
                    or type(condition['value']) not in (str, int, float)):
                raise ValueError('Invalid condition')
            names.add(condition['name'])
        return tuple(sorted(encodeCanonicalContent(condition) for condition in conditions))

    def resolveDefault(self, partID: int, partName: str,
                       sequence: str, strengths: Sequence[Mapping]) -> dict:
        """
        Resolve only this Part's supplied measurements; never scan or write data.

        An enabled rule targets a Part ID. Changed name/hash means a missing match,
        and competing rules for that ID are ambiguous. Invalid files fail closed
        without leaking paths or parse errors into detail responses.
        """
        config, status = self._config, self._status
        if status is not None:
            return _decision(status)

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
        expectedEnvironment = self._environmentIdentity(match['environment'])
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
                        and self._environmentIdentity(environment) == expectedEnvironment):
                    candidates.append(measurementIdentity(partID, record))
            except (KeyError, TypeError, ValueError, RecursionError):
                continue
        if len(candidates) == 1:
            return _decision('selected', rule['id'], candidates[0])
        return _decision('ambiguous' if candidates else 'missing', rule['id'])

    def select(self, partID: int, partName: str,
               sequence: str, strengths: Sequence[Mapping]) -> StrengthSelection:
        """
        Select from eligible records in display order without changing their content.

        The adapter checks raw values before response coercion. A record whose
        optional provenance cannot be hashed can still be the unconfigured first
        eligible value, as before, but cannot match a configured content identity.
        """
        identities = []
        for record in strengths:
            try:
                identities.append(measurementIdentity(partID, record))
            except (TypeError, ValueError, RecursionError):
                identities.append(None)
        default = self.resolveDefault(partID, partName, sequence, strengths)
        status = default['status']
        index = None
        if status == 'selected':
            matches = [i for i, identity in enumerate(identities)
                       if identity == default['measurementID']]
            if len(matches) == 1:
                index, selectionOutcome = matches[0], 'display-default'
            else:
                selectionOutcome = 'default-ambiguous' if len(matches) > 1 else 'default-unavailable'
        elif status == 'unconfigured':
            index = 0 if strengths else None
            selectionOutcome = 'first-valid-default' if index is not None else 'no-valid-measurements'
        else:
            selectionOutcome = 'default-ambiguous' if status == 'ambiguous' else 'default-unavailable'
        return StrengthSelection(default, selectionOutcome, index, identities)


def resolveStrengthDisplayDefault(staticPath: str, partID: int, partName: str,
                                  sequence: str, strengths: Sequence[Mapping]) -> dict:
    """Compatibility entry: read current preferences for this single decision."""
    return StrengthDisplayPreferences(staticPath).resolveDefault(
        partID, partName, sequence, strengths)


def selectStrengthMeasurement(staticPath: str, partID: int, partName: str,
                              sequence: str, strengths: Sequence[Mapping]) -> StrengthSelection:
    """Compatibility entry: read current preferences for this single selection."""
    return StrengthDisplayPreferences(staticPath).select(
        partID, partName, sequence, strengths)
