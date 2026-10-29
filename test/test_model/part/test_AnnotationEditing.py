"""Public annotation read/write contracts; all sequences are synthetic fixtures."""
import json
import unittest
from model.part.Sequence import PartSequence, RegionAnnotation


class AnnotationEditingTests(unittest.TestCase):
    def test_regions_reject_writes_and_keep_legacy_reads_and_json(self):
        sequence = PartSequence('ACGTACGT', regions=[RegionAnnotation(1, 4, 'old')])
        before = sequence.toDict()
        regions = sequence.regions
        self.assertEqual((regions[0].start, regions[0].stop, regions[0].text), (1, 4, 'old'))
        operations = [
            lambda: regions.append(RegionAnnotation(4, 6, 'new')),
            lambda: regions.clear(),
            lambda: regions.__setitem__(0, RegionAnnotation(2, 3, 'new')),
            lambda: regions.__setitem__(slice(None), []),
            lambda: regions.__delitem__(0),
            lambda: setattr(regions[0], 'text', 'changed'),
            lambda: setattr(regions[0], 'start', 2),
            lambda: setattr(regions[0], 'stop', 2),
            lambda: setattr(sequence, 'regions', []),
        ]
        for operation in operations:
            regions = sequence.regions
            with self.subTest(operation=operation):
                with self.assertRaises((AttributeError, TypeError)):
                    operation()
                self.assertEqual(sequence.toDict(), before)
        with self.assertRaises((AttributeError, TypeError)):
            sequence.regions += (RegionAnnotation(4, 6, 'new'),)
        exported = regions[0].toDict()
        exported['text'] = 'changed'
        self.assertEqual(sequence.toDict(), before)
        self.assertEqual(json.loads(json.dumps(before))['regions'],
                         [{'start': 1, 'stop': 4, 'text': 'old'}])
        sequence.annotate(4, 6, 'new')
        self.assertEqual(len(regions), 1)
        self.assertEqual([r.text for r in sequence.regions], ['old', 'new'])
        self.assertEqual(PartSequence.fromDict(sequence.toDict()).toDict(), sequence.toDict())

    def compound_sequence(self):
        # Synthetic joined feature, plus a hidden uncertain feature with the same label.
        sequence = PartSequence('ACGTACGT')
        feature = dict(id='joined', label='fixture', type='misc_feature', strand=-1,
            segments=[dict(start=5, stop=8), dict(start=0, stop=2)],
            coordinateSystem='zero-based-half-open', sequenceSha256=sequence.sequenceSha256,
            status='imported', qualifiers={'note': ['first', 'second']},
            source={'format': 'genbank', 'uploadID': 'original',
                    'originalLocation': 'join{[5:8](-), [0:2](-)}',
                    'rawFormatMetadata': {'synthetic': ['source']}})
        hidden = dict(feature, id='uncertain', status='unverified', segments=[])
        return PartSequence(sequence.sequence, features=[feature, hidden],
                            sourceFiles=[{'format': 'genbank', 'uploadID': 'original'}])

    def test_edit_changes_one_complete_feature_and_preserves_history(self):
        sequence = self.compound_sequence()
        before = sequence.toDictWithoutHistory()
        sequence.editAnnotation('joined', label='renamed')
        changed = sequence.toDict()
        self.assertEqual(changed['features'][0]['label'], 'renamed')
        self.assertEqual(changed['regions'], [dict(start=5, stop=8, text='renamed'),
                                             dict(start=0, stop=2, text='renamed')])
        for field in ('id', 'segments', 'strand', 'qualifiers', 'source', 'status',
                      'type', 'sequenceSha256', 'coordinateSystem'):
            self.assertEqual(changed['features'][0][field], before['features'][0][field])
        self.assertEqual(changed['features'][1], before['features'][1])
        self.assertEqual(changed['sourceFiles'], before['sourceFiles'])
        self.assertEqual(changed['annotationHistory'], [before])
        sequence.editAnnotation('joined', label='renamed')
        self.assertEqual(sequence.toDict(), changed)
        sequence.editAnnotation('joined', label='second edit')
        self.assertEqual(sequence.annotationHistory[0], before)
        self.assertEqual(sequence.annotationHistory[1]['features'][0]['label'], 'renamed')
        restored = PartSequence.fromDict(json.loads(json.dumps(sequence.toDict())))
        self.assertEqual(restored.toDict(), sequence.toDict())

    def test_edit_replaces_segments_and_metadata_without_aliasing_inputs(self):
        sequence = self.compound_sequence()
        before = sequence.toDictWithoutHistory()
        segments = [dict(start=4, stop=8), dict(start=1, stop=3)]
        qualifiers = {'note': ['edited']}
        sequence.editAnnotation('joined', segments=segments, strand=1,
                                featureType='manual', qualifiers=qualifiers)
        segments[0]['start'] = 7
        qualifiers['note'].append('later caller change')
        changed = sequence.toDict()
        feature = changed['features'][0]
        self.assertEqual(feature['segments'], [dict(start=4, stop=8), dict(start=1, stop=3)])
        self.assertEqual(feature['strand'], 1)
        self.assertEqual(feature['type'], 'manual')
        self.assertEqual(feature['qualifiers'], {'note': ['edited']})
        self.assertEqual(feature['source'], before['features'][0]['source'])
        self.assertEqual(changed['annotationHistory'], [before])
        changed['features'][0]['source']['rawFormatMetadata']['synthetic'].append('outside')
        self.assertEqual(sequence.features[0]['source'], before['features'][0]['source'])
        self.assertEqual(sequence.annotationHistory[0], before)

    def test_invalid_edits_are_atomic(self):
        for changes in [
            {'label': 1}, {'featureType': False}, {'strand': True}, {'strand': 2},
            {'segments': []}, {'segments': [dict(start=-1, stop=2)]},
            {'segments': [dict(start=1, stop=9)]}, {'segments': [dict(start=3, stop=3)]},
            {'segments': [dict(start=4, stop=2)]}, {'segments': [dict(start=True, stop=2)]},
            {'segments': [dict(start=0.5, stop=2)]}, {'segments': [dict(start=0)]},
            {'segments': [dict(start=0, stop=2), dict(start=7, stop=10)]},
            {'qualifiers': {'note': 'not a list'}}, {'qualifiers': {'note': [1]}},
        ]:
            with self.subTest(changes=changes):
                sequence = self.compound_sequence()
                before = sequence.toDict()
                with self.assertRaises((TypeError, ValueError)):
                    sequence.editAnnotation('joined', **changes)
                self.assertEqual(sequence.toDict(), before)

    def test_missing_ambiguous_and_stale_features_cannot_be_edited(self):
        sequence = self.compound_sequence()
        for ID in ('missing', '', None):
            before = sequence.toDict()
            with self.assertRaises((KeyError, ValueError)):
                sequence.editAnnotation(ID, label='changed')
            self.assertEqual(sequence.toDict(), before)
        duplicated = PartSequence(sequence.sequence, features=[sequence.features[0]] * 2)
        before = duplicated.toDict()
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            duplicated.editAnnotation('joined', label='changed')
        self.assertEqual(duplicated.toDict(), before)
        sequence.updateSequence('ACGT')
        before = sequence.toDict()
        with self.assertRaisesRegex(ValueError, 'stale'):
            sequence.editAnnotation('joined', label='changed')
        self.assertEqual(sequence.toDict(), before)
        sequence = self.compound_sequence()
        sequence.features[0]['sequenceSha256'] = 'different sequence'
        before = sequence.toDict()
        with self.assertRaises(ValueError):
            sequence.editAnnotation('joined', label='changed')
        self.assertEqual(sequence.toDict(), before)

    def test_uncertain_coordinates_are_not_silently_confirmed(self):
        legacy = PartSequence('ACGT', regions=[RegionAnnotation(1, 3, 'old')])
        for sequence, ID in [(self.compound_sequence(), 'uncertain'),
                             (legacy, legacy.features[0]['id'])]:
            sequence.editAnnotation(ID, label='renamed')
            feature = next(f for f in sequence.features if f['id'] == ID)
            self.assertEqual(feature['status'], 'unverified')
            for changes in ({'segments': [dict(start=0, stop=2)]}, {'strand': 1}):
                before = sequence.toDict()
                with self.assertRaises(ValueError):
                    sequence.editAnnotation(ID, **changes)
                self.assertEqual(sequence.toDict(), before)

    def test_delete_removes_all_segments_of_one_id_and_retains_history(self):
        sequence = self.compound_sequence()
        before = sequence.toDictWithoutHistory()
        sequence.removeAnnotation('joined')
        self.assertEqual([f['id'] for f in sequence.features], ['uncertain'])
        self.assertEqual(sequence.regions, ())
        self.assertEqual(sequence.annotationHistory, [before])
        self.assertEqual(sequence.sourceFiles, before['sourceFiles'])
        removed = sequence.toDict()
        with self.assertRaises(KeyError):
            sequence.removeAnnotation('joined')
        with self.assertRaises(KeyError):
            sequence.editAnnotation('joined', label='changed')
        self.assertEqual(sequence.toDict(), removed)
        sequence.updateSequence('ACGT')
        stale = sequence.toDictWithoutHistory()
        sequence.removeAnnotation('uncertain')
        self.assertEqual(sequence.features, [])
        self.assertEqual(sequence.annotationHistory[-1], stale)
        self.assertEqual(sequence.annotationHistory[0], before)
        self.assertEqual(PartSequence.fromDict(sequence.toDict()).toDict(), sequence.toDict())

    def test_delete_rejects_ambiguous_identity_without_mutation(self):
        fixture = self.compound_sequence()
        sequence = PartSequence(fixture.sequence, features=[fixture.features[0]] * 2)
        before = sequence.toDict()
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            sequence.removeAnnotation('joined')
        self.assertEqual(sequence.toDict(), before)

    def test_simple_annotate_ignores_empty_reversed_and_noninteger_intervals(self):
        sequence = PartSequence('ACGT')
        for start, stop in [(2, 2), (3, 1), (False, 2), (0.5, 2), (0, True), (0, -1)]:
            with self.subTest(start=start, stop=stop):
                before = sequence.toDict()
                sequence.annotate(start, stop, 'invalid')
                self.assertEqual(sequence.toDict(), before)
        sequence.annotate(0, 4, 'whole')
        before = sequence.toDict()
        sequence.annotate(0, 4, 'whole')
        self.assertEqual(sequence.toDict(), before)
