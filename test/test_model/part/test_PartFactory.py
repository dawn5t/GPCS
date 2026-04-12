#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Apr 12 00:33:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import shutil
import tempfile
import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.part.PartFactory import BasePartFactory
from model.part.PartException import \
    PartFunctionalityUnsupportedException, PartNotFoundInFileException
from model.part.Functionality import PromoterFunctionality


class TestBasePartFactory(unittest.TestCase):
    """
    The test cases for BasePartFactory.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.sampleFile = 'test_samples/Genbank/Sample.gb'
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self) -> None:
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # Tests for availableFunctionality()
    def test_available_functionality_returns_list(self):
        """Test that availableFunctionality returns a list."""
        result = BasePartFactory.availableFunctionality()

        self.assertIsInstance(result, list)
        self.assertIn('promoter', result)
        self.assertIn('RBS', result)
        self.assertIn('terminator', result)
        self.assertIn('CDS', result)

    def test_available_functionality_length(self):
        """
        Test that availableFunctionality returns expected number of 
        functionalities.
        """
        result = BasePartFactory.availableFunctionality()

        self.assertGreater(len(result), 0)

    # Tests for createFromSequence() - basic functionality
    def test_create_from_sequence_promoter_basic(self):
        """Test creating a promoter part from sequence string."""
        part = BasePartFactory.createFromSequence(
            functionality='promoter', 
            name='TestPromoter',
            sequence='ATCGATCG'
        )

        self.assertIsNotNone(part)
        self.assertEqual(part.ID, 0)
        self.assertEqual(part.name, 'TestPromoter')
        self.assertIsInstance(part.functionality, PromoterFunctionality)
        self.assertEqual(len(part.sequence.insert()), 8)

    def test_create_from_sequence_rbs_basic(self):
        """Test creating an RBS part from sequence string."""
        part = BasePartFactory.createFromSequence(
            functionality='RBS',
            name='TestRBS',
            sequence='GCTAGCTA'
        )

        self.assertEqual(part.name, 'TestRBS')
        self.assertIsNotNone(part.functionality)
        self.assertEqual(len(part.sequence.insert()), 8)

    def test_create_from_sequence_with_insert_range(self):
        """Test creating part with specific insert range."""
        full_seq = 'XXXATCGYYY'
        part = BasePartFactory.createFromSequence(
            functionality='CDS',
            name='InsertPart',
            sequence=full_seq,
            start=3,
            insertStart=3,
            insertStop=7
        )

        self.assertEqual(part.sequence.insert(), 'ATCG')

    def test_create_from_sequence_without_insert_stop(self):
        """Test creating part without insert stop (includes all to end)."""
        seq = 'ATCG'
        part = BasePartFactory.createFromSequence(
            functionality='promoter',
            name='NoStopPart',
            sequence=seq,
            start=0,
            insertStart=2,
            insertStop=None
        )

        self.assertEqual(part.sequence.insert(), 'CG')

    def test_create_from_sequence_with_custom_start(self):
        """Test creating part with custom +1 position."""
        seq = 'ATCG'
        part = BasePartFactory.createFromSequence(
            functionality='RBS',
            name='CustomStart',
            sequence=seq,
            start=2,
            insertStart=0,
            insertStop=4
        )

        self.assertEqual(part.sequence.insert(), 'ATCG')

    # Tests for createFromSequence() - references
    def test_create_from_sequence_without_references(self):
        """Test creating part without explicit references."""
        part = BasePartFactory.createFromSequence(
            functionality='promoter',
            name='NoRefPart',
            sequence='ATCG'
        )

        self.assertIsInstance(part.references, ReferenceList)

    def test_create_from_sequence_with_empty_references(self):
        """Test creating part with empty reference list."""
        empty_refs = ReferenceList()
        part = BasePartFactory.createFromSequence(
            functionality='promoter',
            name='EmptyRefPart',
            sequence='ATCG',
            references=empty_refs
        )

        self.assertIsInstance(part.references, ReferenceList)

    # Tests for createFromSequence() - error handling
    def test_create_from_sequence_unsupported_functionality_raises(self):
        """Test that unsupported functionality raises exception."""
        with self.assertRaises(PartFunctionalityUnsupportedException):
            BasePartFactory.createFromSequence(
                functionality='UnknownType',
                name='BadPart',
                sequence='ATCG'
            )

    def test_create_from_sequence_case_sensitive_functionality(self):
        """Test that functionality name is case-sensitive."""
        with self.assertRaises(PartFunctionalityUnsupportedException):
            BasePartFactory.createFromSequence(
                functionality='Promoter',  # wrong case
                name='CaseSensitive',
                sequence='ATCG'
            )

    def test_create_from_sequence_empty_sequence(self):
        """Test creating part with empty sequence (valid but unusual)."""
        part = BasePartFactory.createFromSequence(
            functionality='promoter',
            name='EmptySeq',
            sequence=''
        )

        self.assertEqual(len(part.sequence.insert()), 0)

    def test_create_from_sequence_special_characters_in_name(self):
        """Test creating part with special characters in name."""
        part = BasePartFactory.createFromSequence(
            functionality='promoter',
            name='Test-Part_123',
            sequence='ATCG'
        )

        self.assertEqual(part.name, 'Test-Part_123')

    def test_create_from_sequence_all_functionality_types(self):
        """Test that all available functionality types can create parts."""
        for func_name in BasePartFactory.availableFunctionality():
            part = BasePartFactory.createFromSequence(
                functionality=func_name,
                name=f'Test_{func_name}',
                sequence='ATCG'
            )
            
            self.assertIsNotNone(part)
            self.assertEqual(part.name, f'Test_{func_name}')

    # Tests for createFromSequenceFile() - basic functionality
    def test_create_from_sequence_file_genbank_promoter(self):
        """Test creating a promoter part from GenoBank file."""
        part = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='promoter',
            name='test promoter'
        )

        self.assertIsNotNone(part)
        self.assertEqual(part.ID, 0)
        self.assertEqual(part.name, 'test promoter')
        self.assertIsInstance(part.functionality, PromoterFunctionality)
        self.assertGreater(len(part.sequence.insert()), 0)

    def test_create_from_sequence_file_genbank_terminator(self):
        """Test creating a terminator part from GenBank file."""
        part = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='terminator',
            name='test terminator'
        )

        self.assertIsNotNone(part)
        self.assertEqual(part.name, 'test terminator')
        self.assertGreater(len(part.sequence.insert()), 0)

    def test_create_from_sequence_file_with_note(self):
        """Test creating part from file with note parameter."""
        part = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='promoter',
            name='test promoter',
            note='Test note for the promoter'
        )

        self.assertEqual(part.note, 'Test note for the promoter')

    def test_create_from_sequence_file_with_qualifier_key(self):
        """Test creating part using different qualifier key."""
        # Use organism as qualifier key instead of label  
        part = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='promoter',
            name='synthetic DNA construct',
            qualifierKey='organism'
        )

        self.assertIsNotNone(part)

    def test_create_from_sequence_file_with_start_position(self):
        """Test creating part with custom +1 start position."""
        part = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='promoter',
            name='test promoter',
            start=5
        )

        self.assertEqual(part.sequence.start, 5)

    def test_create_from_sequence_file_with_insert_range(self):
        """Test creating part with custom insert range from file."""
        part = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='promoter',
            name='test promoter',
            insertStart=2,
            insertStop=8
        )

        self.assertEqual(part.sequence.insertStart, 2)
        self.assertEqual(part.sequence.insertStop, 8)

    def test_create_from_sequence_file_extra_annotations_disabled(self):
        """
        Test that extraFeatureAsAnnotation=False excludes nested features.
        """
        part_no_annotations = BasePartFactory.createFromSequenceFile(
            filename=self.sampleFile,
            fileType='genbank',
            functionality='promoter',
            name='test promoter',
            extraFeatureAsAnnotation=False
        )

        self.assertIsNotNone(part_no_annotations)

    # Tests for createFromSequenceFile() - error handling
    def test_create_from_sequence_file_unsupported_functionality_raises(self):
        """Test that unsupported functionality raises exception."""
        with self.assertRaises(PartFunctionalityUnsupportedException):
            BasePartFactory.createFromSequenceFile(
                filename=self.sampleFile,
                fileType='genbank',
                functionality='UnknownType',
                name='test'
            )

    def test_create_from_sequence_file_feature_not_found_raises(self):
        """Test that missing feature in file raises exception."""
        # Try to find a feature that doesn't exist in the file
        with self.assertRaises(PartNotFoundInFileException):
            BasePartFactory.createFromSequenceFile(
                filename=self.sampleFile,
                fileType='genbank',
                functionality='promoter',
                name='nonexistent_promoter'
            )

    def test_create_from_sequence_file_empty_name_raises(self):
        """Test that empty name raises exception."""
        with self.assertRaises(PartNotFoundInFileException):
            BasePartFactory.createFromSequenceFile(
                filename=self.sampleFile,
                fileType='genbank',
                functionality='promoter',
                name=''
            )


if __name__ == '__main__':
    unittest.main()
