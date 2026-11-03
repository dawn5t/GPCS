"""Public import contracts exercised with synthetic GenBank files."""
import builtins
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import warnings
from Bio import SeqIO
from Bio.Seq import Seq
from Bio.SeqFeature import SeqFeature, SimpleLocation, CompoundLocation
from fixtures import record, write_snapgene
from model.part.SequenceFactory import PartSequenceFactory as Factory
from model.part.PartFactory import BasePartFactory
from model.part.PartException import PartNotFoundInFileException


class ImportContractTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'synthetic.gb'

    def write(self, features, sequence='AACCGTTA' * 25):
        rec = record()
        rec.seq = Seq(sequence)
        rec.features = features
        SeqIO.write(rec, str(self.path), 'genbank')
        return rec

    def feature(self, location, label):
        return SeqFeature(location, type='misc_feature', qualifiers={'label': [label]})

    def imported(self, **options):
        return Factory.createFromSequenceFile(str(self.path), 'GenBank', 'parent', **options)

    def test_import_hash_is_fresh_after_file_and_sequence_changes(self):
        features = [self.feature(SimpleLocation(0, 8, 1), 'parent'),
                    self.feature(SimpleLocation(1, 3, 1), 'child'),
                    self.feature(SimpleLocation(4, 6, -1), 'reverse')]
        self.write(features, 'AACCGTTA')
        first = self.imported()
        oldHash = sha256(b'AACCGTTA').hexdigest()
        self.write(features, 'TTGGAACC')
        second = self.imported()
        newHash = sha256(b'TTGGAACC').hexdigest()
        self.assertEqual(first.sequenceSha256, oldHash)
        self.assertEqual(second.sequenceSha256, newHash)
        self.assertTrue(all(f['sequenceSha256'] == oldHash for f in first.features))
        self.assertTrue(all(f['sequenceSha256'] == newHash for f in second.features))
        second.updateSequence('ACGT')
        self.assertEqual(second.sequenceSha256, sha256(b'ACGT').hexdigest())
        self.assertTrue(all(f['sequenceSha256'] == newHash and f['status'] == 'stale'
                            for f in second.features))
        self.assertEqual(second.annotationHistory[-1]['sequenceSha256'], newHash)
        self.assertEqual(first.sequence, 'AACCGTTA')

    def test_nonzero_parent_coordinates_and_single_base_on_both_strands(self):
        fragment = 'AACCGTTA' * 10
        for strand, segment, base, expected in (
                (1, (10, 16), (0, 1), fragment),
                (-1, (64, 70), (79, 80), 'TAACGGTT' * 10)):
            with self.subTest(strand=strand):
                self.write([self.feature(SimpleLocation(100, 180, strand), 'parent'),
                            self.feature(SimpleLocation(110, 116, 1), 'child'),
                            self.feature(SimpleLocation(100, 101, 1), 'base')],
                           'G' * 100 + fragment + 'T' * 20)
                result = self.imported(start=3, insertStart=2, insertStop=70)
                self.assertEqual(result.sequence, expected)
                self.assertEqual((result.start, result.insertStart, result.insertStop), (3, 2, 70))
                self.assertEqual(result.features[0]['segments'], [dict(start=segment[0], stop=segment[1])])
                self.assertEqual(result.features[1]['segments'], [dict(start=base[0], stop=base[1])])
                self.assertEqual(result.features[0]['strand'], strand)
                self.assertEqual(result.features[0]['status'], 'imported')
                self.assertEqual(result.featureCoordinateSystem, 'zero-based-half-open')

    def test_outside_is_excluded_and_label_fallback_preserves_qualifiers(self):
        features = [self.feature(SimpleLocation(20, 80, 1), 'parent'),
                    self.feature(SimpleLocation(90, 94, 1), 'outside')]
        for qualifiers in ({'gene': ['gene-name'], 'product': ['ignored']},
                           {'product': ['product-name']}, {'note': ['note-name', 'second']}, {}):
            features.append(SeqFeature(SimpleLocation(30, 34, 1), type='misc_feature', qualifiers=qualifiers))
        self.write(features)
        result = self.imported()
        self.assertEqual([f['label'] for f in result.features],
                         ['gene-name', 'product-name', 'note-name', 'misc_feature'])
        self.assertEqual(result.features[2]['qualifiers']['note'], ['note-name', 'second'])
        self.assertEqual([f['source']['featureIndex'] for f in result.features], [2, 3, 4, 5])

    def test_first_matching_feature_and_record_with_custom_qualifier(self):
        rec = self.write([SeqFeature(SimpleLocation(10, 14, 1), type='misc_feature',
                                   qualifiers={'gene': ['parent']}),
                          SeqFeature(SimpleLocation(20, 30, 1), type='misc_feature',
                                   qualifiers={'gene': ['parent']})], 'A' * 10 + 'CCGT' + 'T' * 186)
        other = record()
        other.id = 'later'
        other.features[0].qualifiers = {'gene': ['parent']}
        SeqIO.write([rec, other], str(self.path), 'genbank')
        result = self.imported(qualifierKey='gene', extraFeatureAsAnnotation=False)
        self.assertEqual(result.sequence, 'CCGT')
        self.assertEqual(result.features, [])
        self.assertEqual(result.sourceFiles[0]['sha256'], sha256(self.path.read_bytes()).hexdigest())
        # A match in a later record is still found when earlier records have no match.
        rec.features = []
        SeqIO.write([rec, other], str(self.path), 'genbank')
        self.assertEqual(len(self.imported(qualifierKey='gene').sequence), 80)

    def test_first_match_does_not_parse_a_later_broken_record(self):
        self.write([self.feature(SimpleLocation(0, 8, 1), 'parent')])
        with self.path.open('a') as stream:
            stream.write('LOCUS       broken\nFEATURES             Location/Qualifiers\n')
        self.assertEqual(self.imported().sequence, 'AACCGTTA')

    def test_repeated_parent_positions_remain_unverified(self):
        parent = CompoundLocation([SimpleLocation(10, 20, 1), SimpleLocation(10, 20, 1)])
        self.write([self.feature(parent, 'parent'), self.feature(SimpleLocation(12, 14, 1), 'child')])
        result = self.imported()
        self.assertEqual(len(result.sequence), 20)
        self.assertEqual(result.features[0]['segments'], [dict(start=2, stop=4)])
        self.assertEqual(result.features[0]['status'], 'unverified')

    def test_unlocated_child_is_preserved_but_unlocated_parent_is_rejected(self):
        self.write([self.feature(SimpleLocation(0, 80, 1), 'parent'),
                    self.feature(SimpleLocation(10, 16, 1), 'unknown')])
        text = self.path.read_text().replace('11..16', '?')
        self.path.write_text(text)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            result = self.imported()
        self.assertEqual(result.features[0]['label'], 'unknown')
        self.assertEqual(result.features[0]['segments'], [])
        self.assertEqual(result.features[0]['status'], 'unverified')
        self.assertEqual(result.features[0]['source']['originalLocation'], 'None')
        self.path.write_text(text.replace('1..80', '?'))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with self.assertRaisesRegex(ValueError, 'Selected parent has no location'):
                self.imported()

    def test_remote_parent_and_no_match_keep_distinct_failures(self):
        self.write([self.feature(SimpleLocation(0, 8, 1, ref='REMOTE'), 'parent')])
        with self.assertRaisesRegex(ValueError, 'references an external sequence'):
            self.imported()
        self.write([self.feature(SimpleLocation(0, 8, 1), 'different')])
        self.assertEqual(self.imported().sequence, '')
        with self.assertRaises(PartNotFoundInFileException):
            BasePartFactory.createFromSequenceFile(str(self.path), 'genbank', 'promoter', 'parent')

    def test_streams_close_on_success_no_match_and_parse_failure(self):
        # Observe the real file handles at the system boundary; parsing stays real.
        realOpen = builtins.open
        for outcome in ('success', 'no-match', 'failure', 'snapgene'):
            with self.subTest(outcome=outcome):
                self.write([self.feature(SimpleLocation(0, 8, 1),
                                         'different' if outcome == 'no-match' else 'parent')])
                if outcome == 'failure':
                    self.path.write_text('LOCUS       broken\n')
                path = write_snapgene(self.path.with_suffix('.dna')) if outcome == 'snapgene' else self.path
                original = path.read_bytes()
                opened = []
                def track(*args, **kwargs):
                    stream = realOpen(*args, **kwargs)
                    if Path(args[0]) == path:
                        opened.append(stream)
                    return stream
                with patch('builtins.open', side_effect=track):
                    if outcome == 'failure':
                        with self.assertRaises(ValueError):
                            self.imported()
                    else:
                        Factory.createFromSequenceFile(str(path), 'snapgene' if outcome == 'snapgene' else 'genbank', 'parent')
                self.assertTrue(opened)
                self.assertTrue(all(stream.closed for stream in opened))
                self.assertEqual(path.read_bytes(), original)
