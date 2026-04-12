#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr 11 19:00:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
import shutil
import tempfile
import unittest
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import PartDB
from model.part.PartRepository import BasePartRepository
from model.part.PartException import PartNotFoundException
from model.part.Part import BasePart
from model.part.Functionality import PromoterFunctionality, RbsFunctionality
from model.part.Sequence import PartSequence


class TestBasePartRepository(unittest.TestCase):
    """
    The test cases for BasePartRepository.
    """
    def setUp(self) -> None:
        """Create a temporary database and directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        config = BaseDatabaseConfig(self.temp_dir)
        self.database = PartDB(config)
        self.repository = BasePartRepository(self.database)

    def tearDown(self) -> None:
        """Clean up temporary directory after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # Tests for __init__() and basic setup
    def test_init_creates_repository_with_database(self):
        """Test repository initialization with database."""
        self.assertIsNotNone(self.repository.database)
        self.assertTrue(os.path.exists(self.repository.database.path))

    # Tests for count()
    def test_count_empty_database_returns_zero(self):
        """Test count on empty database returns 0."""
        count = self.repository.count()

        self.assertIsInstance(count, int)
        self.assertEqual(count, 0)

    def test_count_after_deposit_increases(self):
        """Test count increases after depositing a part."""
        functionality = PromoterFunctionality('test_promoter')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Test_Part', 
                        sequence=sequence)
        self.repository.deposit(part)

        count = self.repository.count()

        self.assertEqual(count, 1)

    def test_count_after_multiple_deposits(self):
        """Test count with multiple parts."""
        for i in range(3):
            functionality = RbsFunctionality(f'rbs_{i}')
            sequence = PartSequence('GCTA', insertStart=0, insertStop=4)
            part = BasePart(None, functionality, name=f'Part_{i}', 
                            sequence=sequence)
            self.repository.deposit(part)

        count = self.repository.count()

        self.assertEqual(count, 3)

    # Tests for exists()
    def test_exists_new_id_returns_false(self):
        """Test exists returns False for new ID."""
        self.assertFalse(self.repository.exists(999))

    def test_exists_after_deposit_returns_true(self):
        """Test exists returns True after depositing part."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Test_Part', 
                        sequence=sequence)
        ID = self.repository.deposit(part)

        self.assertTrue(self.repository.exists(ID))

    def test_exists_after_discard_returns_false(self):
        """Test exists returns False after discarding part."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Test_Part', 
                        sequence=sequence)
        ID = self.repository.deposit(part)

        self.assertTrue(self.repository.exists(ID))

        self.repository.discard(ID)

        self.assertFalse(self.repository.exists(ID))

    # Tests for availableFilters()
    def test_available_filters_returns_list(self):
        """Test that availableFilters returns a list."""
        filters = self.repository.availableFilters()

        self.assertIsInstance(filters, list)
        self.assertIn('ID', filters)
        self.assertIn('name', filters)
        self.assertIn('note', filters)
        self.assertIn('functionality', filters)
        self.assertIn('sequence', filters)

    def test_available_filters_length(self):
        """Test that availableFilters returns expected number of filters."""
        filters = self.repository.availableFilters()

        self.assertEqual(len(filters), 5)

    # Tests for valueType()
    def test_value_type_returns_correct_types(self):
        """Test that valueType returns correct types for each filter."""
        self.assertIs(self.repository.valueType('ID'), int)
        self.assertIs(self.repository.valueType('name'), str)
        self.assertIs(self.repository.valueType('note'), str)
        self.assertIs(self.repository.valueType('functionality'), str)
        self.assertIs(self.repository.valueType('sequence'), str)

    def test_value_type_unknown_filter_returns_none(self):
        """Test valueType returns None for unknown filter."""
        result = self.repository.valueType('unknown_filter')

        self.assertIsNone(result)

    # Tests for deposit() and retrieveByID()
    def test_deposit_and_retrieve_promoter(self):
        """Test deposit and retrieve for promoter part."""
        functionality = PromoterFunctionality('test_promoter')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Deposit_Test', 
                        sequence=sequence)

        ID = self.repository.deposit(part)

        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)

        retrieved = self.repository.retrieveByID(ID)

        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, ID)
        self.assertEqual(retrieved.name, 'Deposit_Test')
        self.assertEqual(retrieved.functionality.name, 'test_promoter')

    def test_deposit_and_retrieve_rbs(self):
        """Test deposit and retrieve for RBS part."""
        functionality = RbsFunctionality('test_rbs')
        sequence = PartSequence('AGCT', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='RBS_Test', 
                        sequence=sequence)

        ID = self.repository.deposit(part)

        retrieved = self.repository.retrieveByID(ID)

        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, 'RBS_Test')
        self.assertEqual(retrieved.functionality.name, 'test_rbs')

    def test_deposit_with_custom_id(self):
        """Test deposit with user-specified ID."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(100, functionality, name='Custom_ID_Test', 
                        sequence=sequence)

        ID = self.repository.deposit(part)

        self.assertEqual(ID, 100)

    def test_deposit_with_none_id_generates_new(self):
        """Test deposit with None ID generates new unique ID."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='AutoGenID_Test', 
                        sequence=sequence)

        ID = self.repository.deposit(part)

        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)
        self.assertTrue(self.repository.exists(ID))

    # Tests for discard()
    def test_discard_valid_part_removes_it(self):
        """Test discarding a valid part removes all its files."""
        functionality = PromoterFunctionality('discard_test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Discard_Test', 
                        sequence=sequence)
        ID = self.repository.deposit(part)

        dataDir = self.database.dataDirectory(ID)
        metaFile = os.path.join(dataDir, 'meta.txt')
        funcFile = os.path.join(dataDir, 'functionality.tsv')
        seqFile = os.path.join(dataDir, 'sequence.json')
        refFile = os.path.join(dataDir, 'reference.json')

        # Verify files exist
        self.assertTrue(os.path.exists(metaFile))
        self.assertTrue(os.path.exists(funcFile))
        self.assertTrue(os.path.exists(seqFile))
        self.assertTrue(os.path.exists(refFile))

        # Discard the part
        self.repository.discard(ID)

        # Verify all files are removed
        self.assertFalse(os.path.exists(dataDir))

    def test_discard_nonexistent_part_raises_exception(self):
        """Test discarding nonexistent part."""
        with self.assertRaises(PartNotFoundException):
            self.repository.discard(999)

    # Tests for searchByName()
    def test_search_by_name_empty_database_returns_empty_list(self):
        """Test searchByName on empty database returns empty list."""
        result = self.repository.searchByName('test')

        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_search_by_name_finds_matching_parts(self):
        """Test searchByName finds parts with matching name."""
        # Deposit parts with different names
        for i in range(3):
            functionality = PromoterFunctionality(f'prom_{i}')
            sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
            part = BasePart(None, functionality, name=f'test_part_{i}', 
                            sequence=sequence)
            self.repository.deposit(part)

        result = self.repository.searchByName('test_part_1')

        self.assertEqual(len(result), 1)

    def test_search_by_name_case_sensitive(self):
        """Test searchByName is case-sensitive."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Case_Test', 
                        sequence=sequence)
        self.repository.deposit(part)

        # Search with different case should not match
        result_lower = self.repository.searchByName('case_test')
        result_upper = self.repository.searchByName('CASE_TEST')
        result_exact = self.repository.searchByName('Case_Test')

        self.assertEqual(len(result_lower), 0)
        self.assertEqual(len(result_upper), 0)
        self.assertEqual(len(result_exact), 1)

    def test_search_by_name_multiple_matches(self):
        """Test searchByName finds all matching parts."""
        # Deposit multiple parts with same name
        for i in range(3):
            functionality = PromoterFunctionality(f'prom_{i}')
            sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
            part = BasePart(None, functionality, name='Same_Name', 
                            sequence=sequence)
            self.repository.deposit(part)

        result = self.repository.searchByName('Same_Name')

        self.assertEqual(len(result), 3)

    # Tests for preview()
    def test_preview_empty_database(self):
        """Test preview on empty database."""
        result = self.repository.preview()

        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 0)
        self.assertEqual(len(result.names), 0)
        self.assertEqual(len(result.functionalities), 0)
        self.assertEqual(len(result.sequences), 0)

    def test_preview_with_parts(self):
        """Test preview returns correct part data."""
        for i in range(3):
            functionality = PromoterFunctionality(f'prom_{i}')
            sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
            part = BasePart(None, functionality, name=f'Part_{i}', 
                            sequence=sequence)
            self.repository.deposit(part)

        result = self.repository.preview()

        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 3)
        self.assertEqual(len(result.names), 3)
        self.assertEqual(len(result.functionalities), 3)
        self.assertEqual(len(result.sequences), 3)

    def test_preview_pagination(self):
        """Test preview pagination with startIndex and size."""
        # Deposit 10 parts
        for i in range(10):
            functionality = PromoterFunctionality(f'prom_{i}')
            sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
            part = BasePart(None, functionality, name=f'Part_{i}', 
                            sequence=sequence)
            self.repository.deposit(part)

        # Get page 2 with size 3 (should get items at indices 5, 6, 7)
        result = self.repository.preview(startIndex=5, size=3)

        self.assertEqual(len(result.IDs), 3)

    # Tests for retrieveByID exceptions
    def test_retrieve_by_id_nonexistent_raises_exception(self):
        """Test retrieving nonexistent ID raises PartNotFoundException."""
        with self.assertRaises(PartNotFoundException):
            self.repository.retrieveByID(999)

    # Tests for searchBySequence()
    def test_search_by_sequence_empty_database_returns_empty_list(self):
        """Test searchBySequence on empty database returns empty list."""
        result = self.repository.searchBySequence('ATCG')

        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_search_by_sequence_finds_matching_parts(self):
        """Test searchBySequence finds parts with matching sequence."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Seq_Test', 
                        sequence=sequence)
        self.repository.deposit(part)

        result = self.repository.searchBySequence('ATCG')

        self.assertEqual(len(result), 1)

    def test_search_by_sequence_case_sensitive(self):
        """Test searchBySequence is case-sensitive."""
        functionality = PromoterFunctionality('test')
        sequence = PartSequence('ATCG', insertStart=0, insertStop=4)
        part = BasePart(None, functionality, name='Seq_Test', 
                        sequence=sequence)
        self.repository.deposit(part)

        result_lower = self.repository.searchBySequence('atcg')
        result_upper = self.repository.searchBySequence('ATCG')

        self.assertEqual(len(result_lower), 0)
        self.assertEqual(len(result_upper), 1)


if __name__ == '__main__':
    unittest.main()
