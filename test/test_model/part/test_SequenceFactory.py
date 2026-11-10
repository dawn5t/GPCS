#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 10:30:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import json
from pathlib import Path
import os
import shutil
import tempfile
import unittest
from model.part.SequenceFactory import PartSequenceFactory
from model.part.Sequence import PartSequence, RegionAnnotation


class TestPartSequenceFactory(unittest.TestCase):
    """
    The test cases for PartSequenceFactory.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.sampleFile1 = 'test_samples/Genbank/Sample.gb'
        self.sampleFile2 = 'test_samples/Genbank/Sample2.gb'
        self.sampleFile3 = 'test_samples/Snapgene/Sample.dna'
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # Tests for createFromJsonFile()
    def test_create_from_json_file_basic(self):
        """Test creating PartSequence from JSON file with sequence only."""
        json_data = {
            'sequence': 'ATGC',
            'start': None,
            'insertStart': 0,
            'insertStop': None
        }
        json_file = os.path.join(self.temp_dir, 'test.json')
        with open(json_file, 'w') as f:
            json.dump(json_data, f)

        result = PartSequenceFactory.createFromJsonFile(json_file)

        self.assertIsInstance(result, PartSequence)
        self.assertEqual(result.sequence, 'ATGC')
        self.assertIsNone(result.start)
        self.assertEqual(result.insertStart, 0)
        self.assertIsNone(result.insertStop)
        self.assertEqual(len(result.regions), 0)

    def test_create_from_json_file_with_regions(self):
        """Test creating PartSequence from JSON file with regions."""
        json_data = {
            'sequence': 'ATGCATGC',
            'start': 1,
            'insertStart': 2,
            'insertStop': 6,
            'regions': [
                {'start': 0, 'stop': 3, 'text': 'promoter'},
                {'start': 4, 'stop': 7, 'text': 'CDS'}
            ]
        }
        json_file = os.path.join(self.temp_dir, 'test.json')
        with open(json_file, 'w') as f:
            json.dump(json_data, f)

        result = PartSequenceFactory.createFromJsonFile(json_file)

        self.assertIsInstance(result, PartSequence)
        self.assertEqual(len(result.regions), 2)
        self.assertEqual(result.regions[0].start, 0)
        self.assertEqual(result.regions[0].stop, 3)
        self.assertEqual(result.regions[0].text, 'promoter')

    def test_create_from_json_file_missing_regions_fields(self):
        """Reject malformed legacy regions before any writeback."""
        json_data = {
            'sequence': 'ATGC',
            'regions': [
                {'start': 0, 'stop': 3, 'text': 'valid'},
                {'start': 4, 'text': 'missing_stop'},
                {'stop': 7, 'text': 'missing_start'}
            ]
        }
        json_file = os.path.join(self.temp_dir, 'test.json')
        with open(json_file, 'w') as f:
            json.dump(json_data, f)

        from infrastructure.file.Annotations import UnsupportedSequenceData
        before = Path(json_file).read_bytes()
        with self.assertRaises(UnsupportedSequenceData):
            PartSequenceFactory.createFromJsonFile(json_file)
        self.assertEqual(Path(json_file).read_bytes(), before)

    def test_create_from_json_file_empty_regions(self):
        """
        Test creating PartSequence from JSON file with an empty region list.
        """
        json_data = {
            'sequence': 'ATGC',
            'regions': []
        }
        json_file = os.path.join(self.temp_dir, 'test.json')
        with open(json_file, 'w') as f:
            json.dump(json_data, f)

        result = PartSequenceFactory.createFromJsonFile(json_file)

        self.assertEqual(len(result.regions), 0)

    def test_create_from_json_file_no_regions_key(self):
        """Test creating PartSequence from JSON file without regions key."""
        json_data = {
            'sequence': 'ATGC'
        }
        json_file = os.path.join(self.temp_dir, 'test.json')
        with open(json_file, 'w') as f:
            json.dump(json_data, f)

        result = PartSequenceFactory.createFromJsonFile(json_file)

        self.assertEqual(len(result.regions), 0)

    # Tests for dumpToDataFile()
    def test_dump_to_json_file_and_reload(self):
        """Test writing PartSequence to JSON and reading it back."""
        original_sequence = PartSequence(
            sequence='ATGC',
            start=1,
            insertStart=0,
            insertStop=4,
            regions=[RegionAnnotation(0, 2, 'promoter')]
        )

        json_file = os.path.join(self.temp_dir, 'test.json')
        PartSequenceFactory.dumpToDataFile(original_sequence, json_file)

        # Verify file was created
        self.assertTrue(os.path.exists(json_file))

        # Reload and verify
        loaded_sequence = PartSequenceFactory.createFromJsonFile(json_file)
        self.assertEqual(loaded_sequence.sequence, 
                         original_sequence.sequence)
        self.assertEqual(loaded_sequence.start, original_sequence.start)
        self.assertEqual(loaded_sequence.insertStart, 
                         original_sequence.insertStart)
        self.assertEqual(loaded_sequence.insertStop, 
                         original_sequence.insertStop)
        self.assertEqual(len(loaded_sequence.regions), 
                         len(original_sequence.regions))

    # Tests for createFromSequenceFile() with real sample files
    def test_create_from_genbank_file_find_promoter(self):
        """
        Test creating PartSequence from Genbank file with promoter feature.
        """
        result = PartSequenceFactory.createFromSequenceFile(
            filename=str(self.sampleFile1),
            fileType='genbank',
            name='test promoter'
        )

        self.assertIsInstance(result, PartSequence)
        self.assertEqual(result.sequence, 'TTTCGTTCCA')
        self.assertGreater(len(result.sequence), 0)

    def test_create_from_genbank_file_find_terminator(self):
        """
        Test creating PartSequence from Genbank file with terminator feature.
        """
        result = PartSequenceFactory.createFromSequenceFile(
            filename=str(self.sampleFile1),
            fileType='genbank',
            name='test terminator'
        )

        self.assertIsInstance(result, PartSequence)
        self.assertEqual(result.sequence, 'GCGTCA')
        self.assertGreater(len(result.sequence), 0)

    def test_create_from_genbank_file_no_matching_feature(self):
        """
        Test that createFromSequenceFile returns empty PartSequence 
        if no match.
        """
        result = PartSequenceFactory.createFromSequenceFile(
            filename=str(self.sampleFile1),
            fileType='genbank',
            name='nonexistent_feature'
        )

        self.assertIsInstance(result, PartSequence)
        self.assertEqual(result.sequence, '')

    def test_create_from_genbank_file_with_extra_annotations(self):
        """
        Test createFromSequenceFile with extra features as annotations 
        from Sample2.gb.
        """
        result = PartSequenceFactory.createFromSequenceFile(
            filename=str(self.sampleFile2),
            fileType='genbank',
            name='testGene',
            extraFeatureAsAnnotation=True
        )

        self.assertIsInstance(result, PartSequence)
        # Should find the feature and potentially extract inner features
        self.assertEqual(result.sequence, 
                         'CACACACACACGCTGCTGCTGCAGCAGCAGCAGAGAGAGAG')

    def test_create_from_snapgene_file(self):
        """Test creating PartSequence from Snapgene file."""
        result = PartSequenceFactory.createFromSequenceFile(
            filename=str(self.sampleFile3),
            fileType='snapgene',
            name='test promoter'
        )
        self.assertIsInstance(result, PartSequence)
        self.assertEqual(result.sequence, 'TTTCGTTCCA')


if __name__ == '__main__':
    unittest.main()
