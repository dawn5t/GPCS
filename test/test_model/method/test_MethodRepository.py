#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 21:37:26 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import MethodDB
from model.method.MethodRepository import BaseMethodRepository
from model.method.MethodException import MethodNotFoundException
from model.method.Method import BaseMethod
from model.method.Operation import BaseOperation, BaseOperatingStep
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.Reference import BaseReference


class TestBaseMethodRepository(unittest.TestCase):
    """
    The test cases for BaseMethodRepository.
    """
    def setUp(self) -> None:
        """Create a temporary database and directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        config = BaseDatabaseConfig(self.temp_dir)
        self.database = MethodDB(config)
        self.repository = BaseMethodRepository(self.database)
    
    def tearDown(self) -> None:
        """Clean up temporary directory after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_simple_method(self, ID: int = 1, name: str = 'Test_Method', 
                             date: str = '', author: str = '') -> BaseMethod:
        """Helper method to create a simple method for testing."""
        step = BaseOperatingStep('Mix reagents', 'Add 10uL of each reagent.')
        operation = BaseOperation([step])
        return BaseMethod(ID, name, operation, date, author)
    
    def _create_method_with_refs(self, ID: int = 2, name: str = 'Ref_Method') \
                                -> BaseMethod:
        """Helper method to create a method with references."""
        step = BaseOperatingStep('Incubate', 'Warm for 5 minutes.')
        operation = BaseOperation([step])
        refs = ReferenceList([
            BaseReference('Smith2024', 'pubmed'),
            BaseReference('Johnson2023', 'pubmed')
        ])
        return BaseMethod(ID, name, operation, '2026-01-15', 'Dr. Smith', refs)
    
    # Tests for __init__
    def test_init_creates_repository_with_database(self):
        """Test repository initialization with database."""
        self.assertIsInstance(self.repository.database, MethodDB)
    
    # Tests for count()
    def test_count_empty_database(self):
        """Test count returns 0 for empty database."""
        self.assertEqual(self.repository.count(), 0)
    
    def test_count_after_single_deposit(self):
        """Test count returns 1 after depositing one method."""
        method = self._create_simple_method()
        self.repository.deposit(method)
        
        self.assertEqual(self.repository.count(), 1)
    
    def test_count_after_multiple_deposits(self):
        """Test count after depositing multiple methods."""
        method1 = self._create_simple_method(1, 'Method1')
        method2 = self._create_simple_method(2, 'Method2')
        method3 = self._create_simple_method(3, 'Method3')
        
        self.repository.deposit(method1)
        self.repository.deposit(method2)
        self.repository.deposit(method3)
        
        self.assertEqual(self.repository.count(), 3)
    
    def test_count_after_discard(self):
        """Test count decreases after discarding method."""
        method1 = self._create_simple_method(1, 'ToKeep')
        method2 = self._create_simple_method(2, 'ToRemove')
        
        self.repository.deposit(method1)
        self.repository.deposit(method2)
        self.repository.discard(2)
        
        self.assertEqual(self.repository.count(), 1)
    
    # Tests for exists()
    def test_exists_new_id_returns_false(self):
        """Test exists returns False for new ID."""
        self.assertFalse(self.repository.exists(999))
    
    def test_exists_after_deposit_returns_true(self):
        """Test exists returns True after depositing method."""
        method = self._create_simple_method(100, 'Existing')
        self.repository.deposit(method)
        
        self.assertTrue(self.repository.exists(100))
    
    def test_exists_after_discard_returns_false(self):
        """Test exists returns False after discarding method."""
        method = self._create_simple_method(101, 'WillBeGone')
        self.repository.deposit(method)
        self.repository.discard(101)
        
        self.assertFalse(self.repository.exists(101))
    
    # Tests for availableFilters()
    def test_available_filters_returns_correct_list(self):
        """Test availableFilters returns the expected filter names."""
        filters = self.repository.availableFilters()
        
        self.assertEqual(filters, ['ID', 'name', 'date', 'author'])
    
    # Tests for valueType()
    def test_value_type_returns_correct_types(self):
        """Test that valueType returns correct types for each filter."""
        self.assertEqual(self.repository.valueType('ID'), int)
        self.assertEqual(self.repository.valueType('name'), str)
        self.assertEqual(self.repository.valueType('date'), str)
        self.assertEqual(self.repository.valueType('author'), str)
    
    def test_value_type_unknown_filter_returns_none(self):
        """Test valueType returns None for unknown filter."""
        self.assertIsNone(self.repository.valueType('nonexistent'))
    
    # Tests for retrieveByID()
    def test_retrieve_by_id_after_deposit(self):
        """Test retrieving method by ID after deposit."""
        original_method = self._create_simple_method(1, 'Retrieved_Method', 
                                                     '2026-02-01', 
                                                     'Author Name')
        self.repository.deposit(original_method)
        
        retrieved_method = self.repository.retrieveByID(1)
        
        self.assertEqual(retrieved_method.ID, 1)
        self.assertEqual(retrieved_method.name, 'Retrieved_Method')
        self.assertEqual(str(retrieved_method.date), '2026-02-01')
        self.assertEqual(retrieved_method.author, 'Author Name')
    
    def test_retrieve_by_id_with_operation(self):
        """Test that operation is correctly retrieved."""
        step1 = BaseOperatingStep('Prepare', 'Set up equipment.')
        step2 = BaseOperatingStep('Execute', 'Run the experiment.')
        operation = BaseOperation([step1, step2])
        
        method = BaseMethod(2, 'Op_Test', operation)
        self.repository.deposit(method)
        metadata = Path(self.database.dataDirectory(2)) / 'meta.txt'
        stored = metadata.read_bytes()

        retrieved = self.repository.retrieveByID(2)

        self.assertEqual(str(retrieved.date), str(method.date))
        self.assertEqual(metadata.read_bytes(), stored)
        self.assertEqual(len(retrieved.operation.steps), 2)
        self.assertEqual(retrieved.operation.steps[0].name, 'Prepare')
        self.assertEqual(retrieved.operation.steps[1].name, 'Execute')
    
    def test_retrieve_by_id_with_references(self):
        """Test that references are correctly retrieved."""
        refs = ReferenceList([
            BaseReference('Pub1', 'pubmed'),
            BaseReference('Pub2', 'pubmed')
        ])
        method = self._create_method_with_refs(3, 'Ref_Test')
        method.references = refs
        self.repository.deposit(method)
        
        retrieved = self.repository.retrieveByID(3)
        
        self.assertEqual(len(retrieved.references), 2)
    
    def test_retrieve_by_id_nonexistent_raises_exception(self):
        """Test retrieving nonexistent ID raises MethodNotFoundException."""
        with self.assertRaises(MethodNotFoundException) as context:
            self.repository.retrieveByID(999)
        
        self.assertEqual(context.exception.methodID, 999)
    
    # Tests for deposit()
    def test_deposit_auto_assigns_id(self):
        """Test that ID is auto-assigned when method.ID is None."""
        method = self._create_simple_method(None, 'AutoID_Method')
        
        assigned_id = self.repository.deposit(method)
        
        self.assertIsNotNone(assigned_id)
        self.assertGreater(assigned_id, 0)
        self.assertTrue(self.repository.exists(assigned_id))
    
    def test_deposit_uses_provided_id(self):
        """Test that provided ID is used."""
        method = self._create_simple_method(555, 'ProvidedID')
        
        assigned_id = self.repository.deposit(method)
        
        self.assertEqual(assigned_id, 555)
    
    def test_deposit_creates_directory_and_files(self):
        """Test that deposit creates directory and files."""
        method = self._create_simple_method(10)
        self.repository.deposit(method)
        
        dataDir = self.database.dataDirectory(10)
        self.assertTrue(os.path.exists(dataDir))
    
    def test_deposit_multiple_methods(self):
        """Test depositing multiple methods."""
        method1 = self._create_simple_method(1, 'Method_A')
        method2 = self._create_simple_method(2, 'Method_B')
        
        id1 = self.repository.deposit(method1)
        id2 = self.repository.deposit(method2)
        
        self.assertEqual(id1, 1)
        self.assertEqual(id2, 2)
        retrieved1 = self.repository.retrieveByID(1)
        retrieved2 = self.repository.retrieveByID(2)
        
        self.assertEqual(retrieved1.name, 'Method_A')
        self.assertEqual(retrieved2.name, 'Method_B')
    
    # Tests for discard()
    def test_discard_valid_method_removes_it(self):
        """Test discarding a valid method removes all its files."""
        method = self._create_simple_method(20, 'ToDiscard')
        self.repository.deposit(method)
        
        self.assertTrue(self.repository.exists(20))
        self.repository.discard(20)
        self.assertFalse(self.repository.exists(20))
    
    def test_discard_nonexistent_raises_exception(self):
        """Test discarding nonexistent ID raises MethodNotFoundException."""
        with self.assertRaises(MethodNotFoundException) as context:
            self.repository.discard(999)
        
        self.assertEqual(context.exception.methodID, 999)
    
    def test_discard_removes_files(self):
        """Test that discard removes all associated files."""
        method = self._create_simple_method(30, 'FilesTest')
        self.repository.deposit(method)
        
        dataDir = self.database.dataDirectory(30)
        metaFile = os.path.join(dataDir, 'meta.txt')
        opFile = os.path.join(dataDir, 'operation.md')
        refFile = os.path.join(dataDir, 'reference.json')
        
        self.repository.discard(30)
        
        self.assertFalse(os.path.exists(dataDir))
        self.assertFalse(os.path.exists(metaFile))
        self.assertFalse(os.path.exists(opFile))
        self.assertFalse(os.path.exists(refFile))
    
    # Tests for preview()
    def test_preview_empty_database(self):
        """Test preview on empty database."""
        preview = self.repository.preview()
        
        self.assertEqual(len(preview.IDs), 0)
        self.assertEqual(len(preview.names), 0)
        self.assertEqual(len(preview.dates), 0)
        self.assertEqual(len(preview.authors), 0)
    
    def test_preview_with_methods(self):
        """Test preview returns correct method data."""
        method1 = self._create_simple_method(1, 'First_Method', '2026-01-01', 
                                             'Author1')
        method2 = self._create_simple_method(2, 'Second_Method', '2026-02-02', 
                                             'Author2')
        
        self.repository.deposit(method1)
        self.repository.deposit(method2)
        
        preview = self.repository.preview()
        
        self.assertEqual(len(preview.IDs), 2)
        self.assertIn(1, preview.IDs)
        self.assertIn('First_Method', preview.names)
    
    def test_preview_pagination(self):
        """Test preview pagination with startIndex and size."""
        for i in range(5):
            method = self._create_simple_method(i + 1, f'Method_{i+1}')
            self.repository.deposit(method)
        
        preview_page1 = self.repository.preview(startIndex=0, size=2)
        preview_page2 = self.repository.preview(startIndex=2, size=2)
        
        self.assertEqual(len(preview_page1.IDs), 2)
        self.assertEqual(len(preview_page2.IDs), 2)


if __name__ == '__main__':
    unittest.main()
