#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Apr 10 22:20:38 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.Sequence import PartSequence, RegionAnnotation


class TestPartSequence(unittest.TestCase):
    """
    The test cases for PartSequence.
    """
    # Tests for __init__()
    def test_initialization_with_all_params(self):
        """Test creating a sequence with all parameters."""
        regions = [RegionAnnotation(0, 10, 'promoter')]
        seq = PartSequence('ATCGATCG', start=0, insertStart=2, insertStop=6, 
                           regions = regions)

        self.assertEqual(seq.sequence, 'ATCGATCG')
        self.assertEqual(seq.start, 0)
        self.assertEqual(seq.insertStart, 2)
        self.assertEqual(seq.insertStop, 6)
        self.assertEqual(len(seq.regions), 1)

    def test_initialization_with_default_values(self):
        """Test creating a sequence with default values."""
        seq = PartSequence()

        self.assertEqual(seq.sequence, '')
        self.assertIsNone(seq.start)
        self.assertEqual(seq.insertStart, 0)
        self.assertIsNone(seq.insertStop)
        self.assertEqual(len(seq.regions), 0)

    def test_initialization_with_sequence_only(self):
        """Test creating a sequence with only the sequence string."""
        seq = PartSequence('ATCG')

        self.assertEqual(seq.sequence, 'ATCG')
        self.assertIsNone(seq.start)
        self.assertEqual(seq.insertStart, 0)

    def test_initialization_regularizes_sequence(self):
        """
        Test that sequence is regularized (uppercased, whitespace removed).
        """
        seq = PartSequence('at cg AT atcg\n\t')

        self.assertEqual(seq.sequence, 'ATCGATATCG')

    def test_initialization_with_lowercase_preserved(self):
        """Test that lowercase sequences are converted to uppercase."""
        seq = PartSequence('atcg')

        self.assertEqual(seq.sequence, 'ATCG')

    def test_initialization_removes_whitespace(self):
        """Test that whitespace is removed from sequence."""
        seq = PartSequence('A T C G')

        self.assertEqual(seq.sequence, 'ATCG')

    def test_initialization_with_none_regions(self):
        """Test creating a sequence with None regions."""
        seq = PartSequence('ATCG', regions=None)

        self.assertIsInstance(seq.regions, tuple)
        self.assertEqual(len(seq.regions), 0)

    # Tests for __eq__()
    def test_equality_identical_sequences(self):
        """Test equality with identical sequences."""
        seq1 = PartSequence('ATCG')
        seq2 = PartSequence('ATCG')

        self.assertEqual(seq1, seq2)

    def test_annotated_sequence_equals_itself(self):
        sequence = PartSequence('ATCG', regions=[RegionAnnotation(0, 2, 'example')])

        self.assertEqual(sequence, sequence)

    def test_equivalent_annotations_survive_serialization(self):
        sequence = PartSequence('ATCG', regions=[RegionAnnotation(0, 2, 'example')])
        restored = PartSequence.fromDict(sequence.toDict())

        self.assertEqual(sequence, restored)
        self.assertEqual(restored, sequence)

    def test_equality_compares_annotation_bounds_and_text(self):
        sequence = PartSequence('ATCG', regions=[RegionAnnotation(0, 2, 'example')])
        for start, stop, text in [(1, 2, 'example'), (0, 3, 'example'), (0, 2, 'other')]:
            with self.subTest(start=start, stop=stop, text=text):
                different = PartSequence('ATCG', regions=[RegionAnnotation(start, stop, text)])
                self.assertNotEqual(sequence, different)

    def test_equality_does_not_compare_annotation_source_identity(self):
        first = PartSequence('ATCG')
        second = PartSequence('ATCG')
        first.annotate(0, 2, 'example')
        second.annotate(0, 2, 'example')

        self.assertEqual(first, second)

    def test_equality_different_sequence(self):
        """Test equality with different sequence strings."""
        seq1 = PartSequence('ATCG')
        seq2 = PartSequence('GCTA')

        self.assertNotEqual(seq1, seq2)

    def test_equality_different_start(self):
        """Test equality with different start positions."""
        seq1 = PartSequence('ATCG', start=0)
        seq2 = PartSequence('ATCG', start=2)

        self.assertNotEqual(seq1, seq2)

    def test_equality_different_regions(self):
        """Test equality with different regions."""
        regions1 = [RegionAnnotation(0, 4, 'region1')]
        regions2 = [RegionAnnotation(0, 4, 'region2')]
        seq1 = PartSequence('ATCG', regions=regions1)
        seq2 = PartSequence('ATCG', regions=regions2)

        self.assertNotEqual(seq1, seq2)

    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        seq = PartSequence('ATCG')

        self.assertNotEqual(seq, "not a sequence")
        self.assertNotEqual(seq, 123)
        self.assertNotEqual(seq, {'sequence': 'ATCG'})

    def test_equality_case_insensitive_sequence_input(self):
        """Test that sequences input with different cases are equal."""
        seq1 = PartSequence('atcg')
        seq2 = PartSequence('ATCG')

        self.assertEqual(seq1, seq2)

    # Tests for __len__()
    def test_length_empty_sequence(self):
        """Test length of empty sequence."""
        seq = PartSequence()

        self.assertEqual(len(seq), 0)

    def test_length_nonempty_sequence(self):
        """Test length of non-empty sequence."""
        seq = PartSequence('ATCGATCG')

        self.assertEqual(len(seq), 8)

    # Tests for __str__()
    def test_str_representation(self):
        """Test string representation returns the sequence."""
        seq = PartSequence('ATCG')

        self.assertEqual(str(seq), 'ATCG')

    # Tests for __getitem__() - single position access
    def test_getitem_positive_index_with_start(self):
        """Test getting character at positive index with start defined."""
        seq = PartSequence('ATCG', start=0)

        self.assertEqual(seq[0], 'A')
        self.assertEqual(seq[1], 'T')
        self.assertEqual(seq[2], 'C')
        self.assertEqual(seq[3], 'G')

    def test_getitem_negative_index_without_start(self):
        """Test getting character at negative index without start."""
        seq = PartSequence('ATCG')  # No start - only upstream sequence

        self.assertEqual(seq[-1], 'G')
        self.assertEqual(seq[-2], 'C')

    def test_getitem_out_of_range_raises_index_error(self):
        """Test that out-of-range access raises IndexError."""
        seq = PartSequence('ATCG', start=0)

        with self.assertRaises(IndexError):
            _ = seq[10]

        with self.assertRaises(IndexError):
            _ = seq[-100]

    # Tests for __getitem__() - slice access
    def test_getitem_slice_with_start(self):
        """Test getting substring via slice with start defined."""
        seq = PartSequence('XATCGATCX', start=1)

        self.assertEqual(seq[0:4], 'ATCG')
        self.assertEqual(seq[2:6], 'CGAT')

    def test_getitem_slice_with_step(self):
        """Test getting substring via slice with step."""
        seq = PartSequence('XATCGATCX', start=1)

        self.assertEqual(seq[0:8:2], 'ACAC')

    def test_getitem_slice_zero_step_raises_value_error(self):
        """Test that slice with step 0 raises ValueError."""
        seq = PartSequence('ATCG', start=0)

        with self.assertRaises(ValueError):
            _ = seq[0:4:0]

    # Tests for annotate()
    def test_annotate_adds_region(self):
        """Test that annotate adds a region annotation."""
        seq = PartSequence('ATCGATCG')
        seq.annotate(0, 4, 'promoter')

        self.assertEqual(len(seq.regions), 1)
        self.assertEqual(seq.regions[0].start, 0)
        self.assertEqual(seq.regions[0].stop, 4)
        self.assertEqual(seq.regions[0].text, 'promoter')

    def test_annotate_multiple_regions(self):
        """Test adding multiple region annotations."""
        seq = PartSequence('ATCGATCG')
        seq.annotate(0, 4, 'promoter')
        seq.annotate(4, 8, 'terminator')

        self.assertEqual(len(seq.regions), 2)

    def test_annotate_duplicate_region_ignored(self):
        """Test that duplicate region annotation is ignored."""
        seq = PartSequence('ATCGATCG')
        seq.annotate(0, 4, 'promoter')
        seq.annotate(0, 4, 'promoter')

        self.assertEqual(len(seq.regions), 1)

    def test_annotate_invalid_start_position(self):
        """Test that annotate with invalid start position does nothing."""
        seq = PartSequence('ATCGATCG')
        seq.annotate(-1, 4, 'invalid')

        self.assertEqual(len(seq.regions), 0)

    def test_annotate_invalid_stop_position(self):
        """Test that annotate with invalid stop position does nothing."""
        seq = PartSequence('ATCGATCG')
        seq.annotate(0, 100, 'invalid')

        self.assertEqual(len(seq.regions), 0)

    # Tests for insert()
    def test_insert_default_range(self):
        """Test insert with default range."""
        seq = PartSequence('ATCGATCG', insertStart=2, insertStop=6)

        self.assertEqual(seq.insert(), 'CGAT')

    def test_insert_full_sequence(self):
        """Test insert when it covers full sequence."""
        seq = PartSequence('ATCG', insertStart=0, insertStop=None)

        self.assertEqual(seq.insert(), 'ATCG')

    # Tests for upstream()
    def test_upstream_no_start_defined(self):
        """Test upstream when start is not defined."""
        seq = PartSequence('ATCG')

        self.assertEqual(seq.upstream(), 'ATCG')

    def test_upstream_with_start(self):
        """Test upstream sequence extraction with start position."""
        seq = PartSequence('AAAATCG', start=10)

        result = seq.upstream()
        self.assertIn('-', result)

    # Tests for regularizeSequence()
    def test_regularize_removal_of_spaces(self):
        """Test that spaces are removed."""
        result = PartSequence.regularizeSequence('A T C G')
        self.assertEqual(result, 'ATCG')

    def test_regularize_removal_of_tabs(self):
        """Test that tabs are removed."""
        result = PartSequence.regularizeSequence('A\tT\tC\tG')
        self.assertEqual(result, 'ATCG')

    def test_regularize_removal_of_newlines(self):
        """Test that newlines are removed."""
        result = PartSequence.regularizeSequence('A\nT\nC\nG')
        self.assertEqual(result, 'ATCG')

    def test_regularize_uppercase_conversion(self):
        """Test that lowercase is converted to uppercase."""
        result = PartSequence.regularizeSequence('atcg')
        self.assertEqual(result, 'ATCG')

    def test_regularize_mixed_case_and_whitespace(self):
        """Test that mixed case and whitespace is handled."""
        result = PartSequence.regularizeSequence('aT cG\n\tAtCg')
        self.assertEqual(result, 'ATCGATCG')

    # Tests for toDict()
    def test_to_dict_with_all_fields(self):
        """Test serialization with all fields."""
        regions = [RegionAnnotation(0, 4, 'promoter')]
        seq = PartSequence('ATCG', start=0, insertStart=1, insertStop=3, 
                           regions=regions)

        data = seq.toDict()

        self.assertEqual(data['sequence'], 'ATCG')
        self.assertEqual(data['start'], 0)
        self.assertEqual(data['insertStart'], 1)
        self.assertEqual(data['insertStop'], 3)
        self.assertEqual(len(data['regions']), 1)

    def test_to_dict_with_default_values(self):
        """Test serialization with default values."""
        seq = PartSequence()

        data = seq.toDict()

        self.assertEqual(data['sequence'], '')
        self.assertIsNone(data['start'])
        self.assertEqual(data['insertStart'], 0)
        self.assertIsNone(data['insertStop'])
        self.assertEqual(data['regions'], [])

    # Tests for fromDict()
    def test_from_dict_with_all_fields(self):
        """Test deserialization with all fields."""
        data = {
            'sequence': 'ATCG',
            'start': 0,
            'insertStart': 1,
            'insertStop': 3,
            'regions': []
        }

        seq = PartSequence.fromDict(data)

        self.assertEqual(seq.sequence, 'ATCG')
        self.assertEqual(seq.start, 0)

    def test_from_dict_missing_fields(self):
        """Test deserialization with missing optional fields."""
        data = {'sequence': 'ATCG'}

        seq = PartSequence.fromDict(data)

        self.assertEqual(seq.sequence, 'ATCG')
        self.assertIsNone(seq.start)

    # Tests for round-trip serialization
    def test_to_and_from_dict_round_trip(self):
        """Test that toDict and fromDict are inverses."""
        original = PartSequence('ATCG', start=0)

        data = original.toDict()
        restored = PartSequence.fromDict(data)

        self.assertEqual(original.sequence, restored.sequence)
        self.assertEqual(original.start, restored.start)

    # Tests for replace()
    def test_replace_entire_sequence(self):
        """Test replacing entire sequence."""
        seq = PartSequence('ATCG')
        seq.replace('GCTA', 0, None)

        self.assertEqual(seq.sequence, 'GCTA')

    def test_replace_partial_sequence(self):
        """Test replacing partial sequence."""
        seq = PartSequence('ATCGATCG')
        seq.replace('XX', 2, 4)

        self.assertEqual(seq.sequence, 'ATXXATCG')

    def test_replace_updates_start_position(self):
        """Test that replace updates start position when needed."""
        seq = PartSequence('AAAAXXXXATCG', start=8)
        seq.replace('XX', 0, 6)

        self.assertEqual(seq.sequence, 'XXXXATCG')
        self.assertEqual(seq.start, 4)

    # Tests for RegionAnnotation
    def test_region_annotation_creation(self):
        """Test creating a RegionAnnotation object."""
        region = RegionAnnotation(0, 10, 'promoter')

        self.assertEqual(region.start, 0)
        self.assertEqual(region.stop, 10)
        self.assertEqual(region.text, 'promoter')

    def test_region_annotation_toDict(self):
        """Test serializing a RegionAnnotation."""
        region = RegionAnnotation(0, 10, 'promoter')

        data = region.toDict()

        self.assertEqual(data['start'], 0)
        self.assertEqual(data['stop'], 10)
        self.assertEqual(data['text'], 'promoter')


if __name__ == '__main__':
    unittest.main()
