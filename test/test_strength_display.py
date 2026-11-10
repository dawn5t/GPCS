"""Display preference contract tests; all configuration files are disposable."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from application.query.StrengthDisplay import (
    StrengthDisplayPreferences, measurementIdentity, resolveStrengthDisplayDefault,
)


class StrengthDisplayTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.file = self.root / 'strength-display.json'
        self.environment = [
            {'name': 'strain', 'value': 'E.coli MG1655', 'unit': ''},
            {'name': 'medium', 'value': 'M9(Gly)', 'unit': ''},
            {'name': 'time', 'value': 5, 'unit': 'h'},
        ]
        self.record = {'measure': {'name': 'strength', 'value': 0, 'unit': 'AU'},
                       'environment': deepcopy(self.environment),
                       'referenceID': None, 'calibrationID': 14}
        self.rule = {'id': 'example-display', 'enabled': True,
                     'part': {'ID': 8, 'name': 'example',
                              'sequenceSha256': hashlib.sha256(b'ATGC').hexdigest()},
                     'match': {'unit': 'AU', 'referenceID': None,
                               'environment': deepcopy(self.environment)}}

    def write(self, rules=None):
        self.file.write_text(json.dumps({'version': 1, 'rules': rules if rules is not None else [self.rule]}), encoding='utf-8')

    def resolve(self, records=None, **kwargs):
        return resolveStrengthDisplayDefault(str(self.root), kwargs.get('partID', 8),
            kwargs.get('partName', 'example'), kwargs.get('sequence', 'ATGC'),
            [self.record] if records is None else records)

    def test_preferences_snapshot_is_stable_and_new_loads_see_file_changes(self):
        self.write()
        preferences = StrengthDisplayPreferences(str(self.root))
        def selected(snapshot):
            return snapshot.select(8, 'example', 'ATGC', [self.record])
        self.assertEqual(selected(preferences).selectionOutcome, 'display-default')
        self.file.write_text('{bad', encoding='utf-8')
        invalid = StrengthDisplayPreferences(str(self.root))
        self.assertEqual(selected(preferences).selectionOutcome, 'display-default')
        self.assertEqual(selected(invalid).default['status'], 'invalid')
        self.assertEqual(self.resolve()['status'], 'invalid')
        self.file.unlink()
        absent = StrengthDisplayPreferences(str(self.root))
        self.write()
        self.assertEqual(selected(absent).selectionOutcome, 'first-valid-default')
        self.assertEqual(selected(invalid).default['status'], 'invalid')
        self.assertEqual(selected(StrengthDisplayPreferences(str(self.root))).selectionOutcome, 'display-default')
        changed = selected(preferences)
        changed.default['status'] = 'changed'
        self.assertEqual(selected(preferences).default['status'], 'selected')
        with tempfile.TemporaryDirectory() as other:
            self.assertEqual(selected(StrengthDisplayPreferences(other)).selectionOutcome, 'first-valid-default')

    def test_complete_selection_preserves_fallback_and_configured_failures(self):
        from application.query.StrengthDisplay import selectStrengthMeasurement
        def select(records):
            return selectStrengthMeasurement(str(self.root), 8, 'example', 'ATGC', records)
        chosen = select([self.record])
        self.assertEqual((chosen.selectionOutcome, chosen.index), ('first-valid-default', 0))
        self.assertEqual(chosen.measurementIDs, [measurementIdentity(8, self.record)])
        self.assertEqual(select([]).selectionOutcome, 'no-valid-measurements')
        self.write()
        self.assertEqual(select([self.record]).selectionOutcome, 'display-default')
        self.assertEqual(select([]).selectionOutcome, 'default-unavailable')
        duplicate = select([self.record, deepcopy(self.record)])
        self.assertEqual((duplicate.selectionOutcome, duplicate.index), ('default-ambiguous', None))
        self.file.write_text('{bad', encoding='utf-8')
        invalid = select([self.record])
        self.assertEqual((invalid.selectionOutcome, invalid.index), ('default-unavailable', None))

    def test_no_file_is_unconfigured_and_does_not_write(self):
        self.assertEqual(self.resolve(), {'version': 1, 'status': 'unconfigured',
            'ruleID': None, 'measurementID': None})
        self.assertEqual(list(self.root.iterdir()), [])

    def test_exact_match_includes_zero_and_does_not_mutate(self):
        self.write()
        before = deepcopy(self.record)
        fileBefore = self.file.read_bytes()
        result = self.resolve()
        self.assertEqual(result['status'], 'selected')
        self.assertEqual(result['measurementID'], measurementIdentity(8, self.record))
        self.assertEqual(result['ruleID'], 'example-display')
        self.assertEqual(self.record, before)
        self.assertEqual(self.file.read_bytes(), fileBefore)
        self.assertNotIn('standard', str(result).lower())

    def test_environment_order_and_exact_numeric_representation(self):
        self.write()
        self.record['environment'].reverse()
        self.record['environment'][0]['value'] = 5.0
        self.assertEqual(self.resolve()['status'], 'selected')

    def test_missing_and_duplicate_measurements(self):
        self.write()
        self.assertEqual(self.resolve([])['status'], 'missing')
        self.assertEqual(self.resolve([self.record, deepcopy(self.record)])['status'], 'ambiguous')
        different = deepcopy(self.record)
        different['measure']['value'] = 2
        self.assertEqual(self.resolve([self.record, different])['status'], 'ambiguous')

    def test_invalid_measure_values_cannot_be_selected_or_create_ambiguity(self):
        self.write()
        for value in ['1', '', None, True, False, float('nan'), float('inf'), -float('inf')]:
            with self.subTest(value=value):
                invalid = deepcopy(self.record)
                invalid['measure']['value'] = value
                self.assertEqual(self.resolve([invalid])['status'], 'missing')
                result = self.resolve([invalid, self.record])
                self.assertEqual(result['status'], 'selected')
                self.assertEqual(result['measurementID'], measurementIdentity(8, self.record))

    def test_unit_reference_and_complete_environment_must_match(self):
        self.write()
        cases = []
        for key, value in [('unit', 'a.u.'), ('referenceID', 0)]:
            record = deepcopy(self.record)
            (record['measure'] if key == 'unit' else record)[key] = value
            cases.append(record)
        for index, key, value in [(0, 'value', 'E.coli DH10B'), (0, 'value', 'E. coli MG1655'),
                                   (1, 'value', 'M9 (Gly)'), (2, 'value', 5.0000001),
                                   (2, 'value', '5'), (2, 'unit', 'hours')]:
            record = deepcopy(self.record)
            record['environment'][index][key] = value
            cases.append(record)
        for environment in [self.environment[:-1], self.environment + [{'name': 'temperature', 'value': 37, 'unit': 'C'}],
                            self.environment + [self.environment[0]]]:
            record = deepcopy(self.record)
            record['environment'] = environment
            cases.append(record)
        for record in cases:
            with self.subTest(record=record):
                self.assertEqual(self.resolve([record])['status'], 'missing')

    def test_name_sequence_and_part_id_are_guards(self):
        self.write()
        self.assertEqual(self.resolve(partName='Example')['status'], 'missing')
        self.assertEqual(self.resolve(sequence='ATGA')['status'], 'missing')
        self.assertEqual(self.resolve(partID=9)['status'], 'unconfigured')

    def test_disabled_unrelated_and_empty_rules(self):
        self.rule['enabled'] = False
        self.write()
        self.assertEqual(self.resolve()['status'], 'unconfigured')
        self.rule['enabled'] = True
        self.rule['part']['ID'] = 9
        self.write()
        self.assertEqual(self.resolve()['status'], 'unconfigured')
        self.write([])
        self.assertEqual(self.resolve()['status'], 'unconfigured')

    def test_multiple_applicable_rules_are_ambiguous(self):
        another = deepcopy(self.rule)
        another['id'] = 'another'
        another['match']['unit'] = 'other'
        self.write([self.rule, another])
        self.assertEqual(self.resolve(), {'version': 1, 'status': 'ambiguous',
            'ruleID': None, 'measurementID': None})

    def test_bad_files_never_escape_into_detail(self):
        payloads = ['{', 'null', '[]', '{"version":1,"version":1,"rules":[]}',
                    '{"version":2,"rules":[]}', '{"version":true,"rules":[]}',
                    '{"version":1,"rules":{},"extra":1}', '\ufeff{}']
        for payload in payloads:
            with self.subTest(payload=payload):
                self.file.write_text(payload, encoding='utf-8')
                self.assertEqual(self.resolve()['status'], 'invalid')
        self.file.write_bytes(b'\xff')
        self.assertEqual(self.resolve()['status'], 'invalid')
        with patch('pathlib.Path.open', side_effect=PermissionError('private/path')):
            result = self.resolve()
        self.assertEqual(result['status'], 'invalid')
        self.assertNotIn('private', str(result))

    def test_valid_configuration_at_one_mib_is_accepted_but_one_extra_byte_is_invalid(self):
        self.write()
        payload = self.file.read_bytes()
        payload += b' ' * (1024 * 1024 - len(payload))
        self.file.write_bytes(payload)
        self.assertEqual(self.resolve()['status'], 'selected')
        self.file.write_bytes(payload + b' ')
        self.assertEqual(self.resolve()['status'], 'invalid')

    def test_measurement_identity_matches_fixed_pre_refactor_vectors(self):
        # Captured from Core 1f24215 before the encoding interface was renamed.
        self.assertEqual(measurementIdentity(8, self.record),
            '6457d7df0382a3f1b11a5a5d69ad1b1688deb4562ed58ab92fd01c8eb569330f')
        vectors = [
            ({'experimentID': 1}, '075808f2d1a3d0ecf5a490f4e5e992ad1760d6113a9981bfcef8a0ac18fafbd8'),
            ({'samples': [1, 2]}, 'c4a3ab143143e0613dae5df8eff5382acebd5004cd5f79c9286c63e669f03d19'),
            ({'samples': [2, 1]}, 'f30cd5b98cb5add2dd3662d2f616ae6dc49e823ff6fe4b4884af9bcd31cda351'),
        ]
        for provenance, expected in vectors:
            with self.subTest(provenance=provenance):
                record = deepcopy(self.record)
                record['provenance'] = provenance
                self.assertEqual(measurementIdentity(8, record), expected)

    def test_strict_rule_validation(self):
        mutations = [lambda r: r.update(extra=1), lambda r: r.update(enabled=1),
                     lambda r: r.update(id=''), lambda r: r['part'].update(ID=True),
                     lambda r: r['part'].update(sequenceSha256='bad'),
                     lambda r: r['match'].update(referenceID=True),
                     lambda r: r['match'].update(environment=None),
                     lambda r: r['match']['environment'].append(deepcopy(self.environment[0])),
                     lambda r: r['match']['environment'][0].update(value=True),
                     lambda r: r['match']['environment'][0].update(value=float('nan'))]
        for mutate in mutations:
            rule = deepcopy(self.rule)
            mutate(rule)
            self.write([rule])
            self.assertEqual(self.resolve()['status'], 'invalid')
        self.write([self.rule, self.rule])
        self.assertEqual(self.resolve()['status'], 'invalid')

    def test_identity_stable_for_reordering_and_unrelated_records(self):
        identity = measurementIdentity(8, self.record)
        reordered = dict(reversed(list(deepcopy(self.record).items())))
        reordered['environment'].reverse()
        self.assertEqual(identity, measurementIdentity(8, reordered))
        self.assertEqual(identity, measurementIdentity(8, deepcopy(self.record)))
        self.write()
        unrelated = deepcopy(self.record)
        unrelated['measure']['unit'] = 'other'
        self.assertEqual(self.resolve([unrelated, self.record])['measurementID'], identity)
        self.assertEqual(self.resolve([self.record, unrelated])['measurementID'], identity)

    def test_identity_changes_for_value_environment_reference_calibration_method_provenance(self):
        identity = measurementIdentity(8, self.record)
        mutations = [lambda r: r['measure'].update(value=1), lambda r: r['measure'].update(unit='other'),
                     lambda r: r['measure'].update(distribution={'values': [1, 2], 'densities': [2, 3]}),
                     lambda r: r['environment'][2].update(value=6), lambda r: r.update(referenceID=0),
                     lambda r: r.update(calibrationID=15), lambda r: r.update(methodID=1),
                     lambda r: r.update(provenance={'experimentID': 1})]
        for mutate in mutations:
            record = deepcopy(self.record)
            mutate(record)
            self.assertNotEqual(measurementIdentity(8, record), identity)
        self.assertNotEqual(measurementIdentity(9, self.record), identity)

    def test_identity_keeps_numeric_text_and_structured_provenance_distinct(self):
        identities = []
        for value in [1, '1', {'number': '1'}, ['number', '1'], True, None]:
            record = deepcopy(self.record)
            record['provenance'] = value
            identities.append(measurementIdentity(8, record))
        self.assertEqual(len(set(identities)), len(identities))


if __name__ == '__main__':
    unittest.main()
