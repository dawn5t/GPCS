"""Annotation value operations through the sequence public interface."""
from copy import deepcopy
import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from model.part.SequenceFactory import PartSequenceFactory
from model.part.Sequence import PartSequence


class AnnotationValueTests(unittest.TestCase):
    def test_edit_checks_the_original_value_and_preserves_history(self):
        sequence = PartSequence('ACGTACGT')
        sequence.annotate(0, 3, 'first')
        expected = deepcopy(sequence.features[0])
        before = sequence.toDictWithoutHistory()
        sequence.editAnnotation(0, expectedFeature=expected, label='edited')
        self.assertEqual(sequence.features[0]['label'], 'edited')
        self.assertNotIn('id', sequence.features[0])
        self.assertNotIn('sequenceSha256', sequence.features[0])
        self.assertEqual(sequence.annotationHistory, [before])
        changed = sequence.toDict()
        with self.assertRaisesRegex(ValueError, 'changed'):
            sequence.removeAnnotation(0, expectedFeature=expected)
        self.assertEqual(sequence.toDict(), changed)
        sequence.removeAnnotation(0, expectedFeature=deepcopy(sequence.features[0]))
        self.assertEqual(sequence.features, [])

    def test_old_file_mismatch_becomes_stale_and_keeps_source_and_history(self):
        sequence = PartSequence('ACGT')
        sequence.annotate(0, 2, 'old')
        old = sequence.toDict()
        old['featuresVersion'] = 1
        old['features'][0].update(id='old-uuid', sequenceSha256='different')
        old['features'][0]['source']['extension'] = {'notes': ['keep']}
        old['annotationHistory'] = [{'sequence': 'AA', 'featuresVersion': 1, 'custom': 'keep'}]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sequence.json'
            path.write_text(json.dumps(old), encoding='utf-8')
            loaded = PartSequenceFactory.createFromJsonFile(str(path))
            self.assertEqual(loaded.features[0]['status'], 'stale')
            self.assertNotIn('id', loaded.features[0])
            self.assertNotIn('sequenceSha256', loaded.features[0])
            self.assertEqual(loaded.features[0]['source']['extension'], {'notes': ['keep']})
            self.assertEqual(loaded.annotationHistory, old['annotationHistory'])
            self.assertEqual(json.loads(path.read_text()), old)
            PartSequenceFactory.dumpToDataFile(loaded, str(path))
            saved = json.loads(path.read_text())
            self.assertNotIn('featuresVersion', saved)
            self.assertEqual(PartSequenceFactory.createFromJsonFile(str(path)).toDict(), saved)

    def test_unknown_format_is_rejected_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sequence.json'
            original = '{"sequence":"ACGT","featuresVersion":2,"features":[]}'
            path.write_text(original, encoding='utf-8')
            with self.assertRaises(ValueError):
                PartSequenceFactory.createFromJsonFile(str(path))
            self.assertEqual(path.read_text(), original)

    def test_failed_replacement_preserves_existing_sequence_document(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sequence.json'
            path.write_text('{"sequence":"AA"}', encoding='utf-8')
            with patch('os.replace', side_effect=OSError('injected failure')):
                with self.assertRaises(OSError):
                    PartSequenceFactory.dumpToDataFile(PartSequence('CC'), str(path))
            self.assertEqual(path.read_text(), '{"sequence":"AA"}')
            self.assertEqual([item.name for item in path.parent.iterdir()], ['sequence.json'])

    def test_malformed_legacy_regions_and_null_features_are_rejected(self):
        for fields in (
            {'regions': [{'start': 0, 'stop': 2}]},
            {'regions': [{'start': True, 'stop': 2, 'text': 'bad'}]},
            {'regions': [{'start': 0, 'stop': 2, 'text': 12}]},
            {'regions': None},
            {'features': None, 'regions': [{'start': 0, 'stop': 2, 'text': 'keep'}]},
        ):
            with self.subTest(fields=fields):
                with self.assertRaises(ValueError):
                    PartSequence.fromDict(dict(sequence='ACGT', **fields))
