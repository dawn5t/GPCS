#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr 6 20:08:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
import shutil
import tempfile
import unittest
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import ContextDB
from model.context.ContextRepository import BaseContextRepository
from model.context.ContextException import ContextNotFoundException
from model.context.Unit import \
    ReplicationUnit, TranscriptionUnit, TranslationUnit
from model.context.Replication import ReplicationalContext
from model.context.Transcription import TranscriptionalContext
from model.context.Translation import TranslationalContext


class TestBaseContextRepository(unittest.TestCase):
    """
    The test cases for BaseContextRepository.
    """
    
    def setUp(self) -> None:
        """Create a temporary database and directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        config = BaseDatabaseConfig(self.temp_dir)
        self.database = ContextDB(config)
        self.repository = BaseContextRepository(self.database)
    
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
        """Test count increases after depositing a context."""
        # Deposit one context
        unit = ReplicationUnit('test_unit')
        context = ReplicationalContext(None, 'E. coli', unit, 'Test_Context')
        self.repository.deposit(context)
        
        count = self.repository.count()
        
        self.assertEqual(count, 1)
    
    def test_count_after_multiple_deposits(self):
        """Test count with multiple contexts."""
        for i in range(3):
            unit = ReplicationUnit(f'unit_{i}')
            context = ReplicationalContext(None, f'Host_{i}', unit, 
                                           f'Context_{i}')
            self.repository.deposit(context)
        
        count = self.repository.count()
        
        self.assertEqual(count, 3)
    
    # Tests for exists()
    def test_exists_new_id_returns_false(self):
        """Test exists returns False for new ID."""
        self.assertFalse(self.repository.exists(999))
    
    def test_exists_after_deposit_returns_true(self):
        """Test exists returns True after depositing context."""
        unit = ReplicationUnit('test_unit')
        context = ReplicationalContext(None, 'E. coli', unit, 'Test_Context')
        ID = self.repository.deposit(context)
        
        self.assertTrue(self.repository.exists(ID))
    
    def test_exists_after_discard_returns_false(self):
        """Test exists returns False after discarding context."""
        unit = ReplicationUnit('test_unit')
        context = ReplicationalContext(None, 'E. coli', unit, 'Test_Context')
        ID = self.repository.deposit(context)
        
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
        self.assertIn('contextType', filters)
        self.assertIn('host', filters)
        self.assertIn('partID', filters)
    
    def test_available_filters_length(self):
        """Test that availableFilters returns expected number of filters."""
        filters = self.repository.availableFilters()
        
        self.assertEqual(len(filters), 5)
    
    # Tests for valueType()
    def test_value_type_returns_correct_types(self):
        """Test that valueType returns correct types for each filter."""
        self.assertIs(self.repository.valueType('ID'), int)
        self.assertIs(self.repository.valueType('name'), str)
        self.assertIs(self.repository.valueType('contextType'), str)
        self.assertIs(self.repository.valueType('host'), str)
        self.assertIs(self.repository.valueType('partID'), int)
    
    def test_value_type_unknown_filter_returns_none(self):
        """Test valueType returns None for unknown filter."""
        result = self.repository.valueType('unknown_filter')
        
        self.assertIsNone(result)
    
    # Tests for deposit() and retrieveByID()
    def test_deposit_and_retrieve_replication(self):
        """Test deposit and retrieve for ReplicationalContext."""
        unit = ReplicationUnit('ori_test')
        context = ReplicationalContext(None, 'E. coli', unit, 'Deposit_Test')
        
        ID = self.repository.deposit(context)
        
        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)
        
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, ID)
        self.assertEqual(retrieved.name, 'Deposit_Test')
        self.assertEqual(retrieved.host, 'E. coli')
        self.assertEqual(retrieved.contextType, 'replication')
    
    def test_deposit_and_retrieve_transcription(self):
        """Test deposit and retrieve for TranscriptionalContext."""
        unit = TranscriptionUnit('prom_test')
        context = TranscriptionalContext(None, 'E. coli', unit, 
                                         'Transcript_Test')
        
        ID = self.repository.deposit(context)
        
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, 'Transcript_Test')
        self.assertEqual(retrieved.contextType, 'transcription')
    
    def test_deposit_and_retrieve_translation(self):
        """Test deposit and retrieve for TranslationalContext."""
        unit = TranslationUnit('cds_test')
        context = TranslationalContext(None, 'E. coli', unit, 'Transl_Test')
        
        ID = self.repository.deposit(context)
        
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, 'Transl_Test')
        self.assertEqual(retrieved.contextType, 'translation')
    
    def test_deposit_with_custom_id(self):
        """Test deposit with user-specified ID."""
        unit = ReplicationUnit('test_unit')
        context = ReplicationalContext(100, 'E. coli', unit, 'Custom_ID_Test')
        
        ID = self.repository.deposit(context)
        
        self.assertEqual(ID, 100)
    
    def test_deposit_without_unit(self):
        """Test deposit of context without unit (minimal context)."""
        from model.context.Context import BaseContext
        
        context = BaseContext(200, 'replication', 'E. coli')
        context.name = 'Minimal_Context'
        
        ID = self.repository.deposit(context)
        
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, 200)
    
    # Tests for discard()
    def test_discard_valid_context_removes_it(self):
        """Test discarding a valid context removes all its files."""
        unit = ReplicationUnit('discard_test')
        context = ReplicationalContext(None, 'E. coli', unit, 'Discard_Test')
        ID = self.repository.deposit(context)
        
        dataDir = self.database.dataDirectory(ID)
        metaFile = os.path.join(dataDir, 'meta.txt')
        unitFile = os.path.join(dataDir, 'unit.json')
        refFile = os.path.join(dataDir, 'reference.json')
        
        # Verify files exist
        self.assertTrue(os.path.exists(metaFile))
        self.assertTrue(os.path.exists(unitFile))
        self.assertTrue(os.path.exists(refFile))
        
        # Discard the context
        self.repository.discard(ID)
        
        # Verify all files are removed
        self.assertFalse(os.path.exists(dataDir))
    
    def test_discard_nonexistent_context_raises_exception(self):
        """Test discarding nonexistent context."""
        with self.assertRaises(ContextNotFoundException):
            self.repository.discard(999)
    
    # Tests for searchByName()
    def test_search_by_name_empty_database_returns_empty_list(self):
        """Test searchByName on empty database returns empty list."""
        result = self.repository.searchByName('test')
        
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)
    
    def test_search_by_name_finds_matching_contexts(self):
        """Test searchByName finds contexts with matching name."""
        # Deposit contexts with different names
        for i in range(3):
            unit = ReplicationUnit(f'unit_{i}')
            context = ReplicationalContext(None, 'E. coli', unit, 
                                          f'test_context_{i}')
            self.repository.deposit(context)
        
        result = self.repository.searchByName('test_context_1')
        
        self.assertEqual(len(result), 1)
    
    def test_search_by_name_case_sensitive(self):
        """Test searchByName is case-sensitive."""
        unit = ReplicationUnit('test_unit')
        context = ReplicationalContext(None, 'E. coli', unit, 'Case_Test')
        self.repository.deposit(context)
        
        # Search with different case should not match
        result_lower = self.repository.searchByName('case_test')
        result_upper = self.repository.searchByName('CASE_TEST')
        result_exact = self.repository.searchByName('Case_Test')
        
        self.assertEqual(len(result_lower), 0)
        self.assertEqual(len(result_upper), 0)
        self.assertEqual(len(result_exact), 1)
    
    def test_search_by_name_multiple_matches(self):
        """Test searchByName finds all matching contexts."""
        # Deposit multiple contexts with same name
        for i in range(3):
            unit = ReplicationUnit(f'unit_{i}')
            context = ReplicationalContext(None, f'Host_{i}', unit, 
                                           'Same_Name')
            self.repository.deposit(context)
        
        result = self.repository.searchByName('Same_Name')
        
        self.assertEqual(len(result), 3)
    
    # Tests for preview() 
    def test_preview_empty_database(self):
        """Test preview on empty database."""
        result = self.repository.preview()
        
        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 0)
        self.assertEqual(len(result.names), 0)
    
    def test_preview_with_contexts(self):
        """Test preview returns correct context data."""
        for i in range(3):
            unit = ReplicationUnit(f'unit_{i}')
            context = ReplicationalContext(None, f'Host_{i}', unit, 
                                          f'Context_{i}')
            self.repository.deposit(context)
        
        result = self.repository.preview()
        
        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 3)
        self.assertEqual(len(result.names), 3)
        self.assertEqual(len(result.types), 3)
        self.assertEqual(len(result.hosts), 3)
    
    def test_preview_pagination(self):
        """Test preview pagination with startIndex and size."""
        # Deposit 10 contexts
        for i in range(10):
            unit = ReplicationUnit(f'unit_{i}')
            context = ReplicationalContext(None, f'Host_{i}', unit, 
                                          f'Context_{i}')
            self.repository.deposit(context)
        
        # Get page 2 with size 3 (should get items 6, 7, 8)
        result = self.repository.preview(startIndex = 5, size = 3)
        
        self.assertEqual(len(result.IDs), 3)
    
    # Tests for retrieveByID exceptions
    def test_retrieve_by_id_nonexistent_raises_exception(self):
        """Test retrieving nonexistent ID raises ContextNotFoundException."""
        with self.assertRaises(ContextNotFoundException):
            self.repository.retrieveByID(999)


if __name__ == '__main__':
    unittest.main()
