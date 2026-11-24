#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 21:15:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import ExperimentDB
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.experiment.ExperimentException import ExperimentNotFoundException
from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from model.experiment.Gene import BaseGene
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure


class TestBaseExperimentRepository(unittest.TestCase):
    """
    The test cases for BaseExperimentRepository.
    """
    def setUp(self) -> None:
        """Create a temporary database and directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        config = BaseDatabaseConfig(self.temp_dir)
        self.database = ExperimentDB(config)
        self.repository = BaseExperimentRepository(self.database)
    
    def tearDown(self) -> None:
        """Clean up temporary directory after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_simple_experiment(self, name: str, date: str = '2026-01-01',
                                  author: str = 'Test Author') \
                                 -> BaseExperiment:
        """Helper method to create a simple experiment for testing."""
        experiment = BaseExperiment(None, name=name, date=date, author=author)
        return experiment
    
    def _create_experiment_with_measurement(self, name: str) \
                                           -> BaseExperiment:
        """Helper method to create an experiment with a measurement record."""
        experiment = self._create_simple_experiment(name)
        
        measure = BaseMeasure('expression', 100.5, 'AU')
        environment = BaseEnvironment()
        gene = BaseGene(contextID = 1, partIDs = {10, 20})
        
        measurement = BaseMeasurement('m1', measure, 'sample_1', gene, 
                                      environment)
        experiment.addRecord(measurement)
        
        return experiment
    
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
        """Test count increases after depositing an experiment."""
        experiment = self._create_simple_experiment('Test_Experiment')
        self.repository.deposit(experiment)
        
        count = self.repository.count()
        
        self.assertEqual(count, 1)
    
    def test_count_after_multiple_deposits(self):
        """Test count with multiple experiments."""
        for i in range(3):
            experiment = self._create_simple_experiment(
                f'Experiment_{i}', date=f'2026-01-{i+1:02d}')
            self.repository.deposit(experiment)
        
        count = self.repository.count()
        
        self.assertEqual(count, 3)
    
    # Tests for exists()
    def test_exists_new_id_returns_false(self):
        """Test exists returns False for new ID."""
        self.assertFalse(self.repository.exists(999))
    
    def test_exists_after_deposit_returns_true(self):
        """Test exists returns True after depositing experiment."""
        experiment = self._create_simple_experiment('Test_Experiment')
        ID = self.repository.deposit(experiment)
        
        self.assertTrue(self.repository.exists(ID))
    
    def test_exists_after_discard_returns_false(self):
        """Test exists returns False after discarding experiment."""
        experiment = self._create_simple_experiment('Test_Experiment')
        ID = self.repository.deposit(experiment)
        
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
        self.assertIn('date', filters)
        self.assertIn('author', filters)
        self.assertIn('recordCount', filters)
        self.assertIn('contextID', filters)
        self.assertIn('partID', filters)
    
    def test_available_filters_length(self):
        """Test that availableFilters returns expected number of filters."""
        filters = self.repository.availableFilters()
        
        self.assertEqual(len(filters), 7)
    
    # Tests for valueType()
    def test_value_type_returns_correct_types(self):
        """Test that valueType returns correct types for each filter."""
        self.assertIs(self.repository.valueType('ID'), int)
        self.assertIs(self.repository.valueType('name'), str)
        self.assertIs(self.repository.valueType('date'), str)
        self.assertIs(self.repository.valueType('author'), str)
        self.assertIs(self.repository.valueType('recordCount'), int)
        self.assertIs(self.repository.valueType('contextID'), int)
        self.assertIs(self.repository.valueType('partID'), int)
    
    def test_value_type_unknown_filter_returns_none(self):
        """Test valueType returns None for unknown filter."""
        result = self.repository.valueType('unknown_filter')
        
        self.assertIsNone(result)
    
    # Tests for deposit() and retrieveByID()
    def test_deposit_and_retrieve_basic_experiment(self):
        """Test deposit and retrieve for basic experiment without records."""
        experiment = self._create_simple_experiment(
            'Test_Exp', date='2026-01-15', author='John Doe')
        
        ID = self.repository.deposit(experiment)
        
        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)
        
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, ID)
        self.assertEqual(retrieved.name, 'Test_Exp')
        self.assertEqual(str(retrieved.date), '2026-01-15')
        self.assertEqual(retrieved.author, 'John Doe')

    def test_deposit_and_retrieve_default_date(self):
        experiment = BaseExperiment(1, name='Default date')
        itemID = self.repository.deposit(experiment)
        metadata = Path(self.database.dataDirectory(itemID)) / 'meta.txt'
        stored = metadata.read_bytes()

        retrieved = self.repository.retrieveByID(itemID)

        self.assertEqual(str(retrieved.date), str(experiment.date))
        self.assertEqual(retrieved.name, experiment.name)
        self.assertEqual(metadata.read_bytes(), stored)
    
    def test_deposit_and_retrieve_experiment_with_records(self):
        """
        Test deposit and retrieve for experiment with measurement records.
        """
        experiment = \
            self._create_experiment_with_measurement('Experiment_With_Records')
        
        ID = self.repository.deposit(experiment)
        
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, ID)
        self.assertEqual(retrieved.name, 'Experiment_With_Records')
        self.assertEqual(len(retrieved.records), 1)
    
    def test_deposit_with_custom_id(self):
        """Test deposit with user-specified ID."""
        experiment = BaseExperiment(100, name = 'Custom_ID_Test', 
                                    date = '2026-02-01', author = 'Test')
        
        ID = self.repository.deposit(experiment)
        
        self.assertEqual(ID, 100)
    
    def test_deposit_generates_new_id_when_none(self):
        """Test deposit generates a new ID when experiment has no ID."""
        experiment = BaseExperiment(None, name = 'No_ID_Test', 
                                    date = '2026-02-01', author = 'Test')
        
        ID = self.repository.deposit(experiment)
        
        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)
    
    # Tests for discard()
    def test_discard_valid_experiment_removes_it(self):
        """Test discarding a valid experiment removes all its files."""
        experiment = self._create_simple_experiment('Discard_Test')
        ID = self.repository.deposit(experiment)
        
        dataDir = self.database.dataDirectory(ID)
        metaFile = os.path.join(dataDir, 'meta.txt')
        referenceFile = os.path.join(dataDir, 'reference.json')
        
        # Verify files exist
        self.assertTrue(os.path.exists(metaFile))
        self.assertTrue(os.path.exists(referenceFile))
        
        # Discard the experiment
        self.repository.discard(ID)
        
        # Verify all files are removed
        self.assertFalse(os.path.exists(dataDir))
    
    def test_discard_nonexistent_experiment_raises_exception(self):
        """Test discarding nonexistent experiment."""
        with self.assertRaises(ExperimentNotFoundException):
            self.repository.discard(999)
    
    # Tests for preview()
    def test_preview_empty_database(self):
        """Test preview on empty database."""
        result = self.repository.preview()
        
        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 0)
        self.assertEqual(len(result.names), 0)
    
    def test_preview_with_experiments(self):
        """Test preview returns correct experiment data."""
        for i in range(3):
            experiment = self._create_simple_experiment(
                f'Exp_{i}', date=f'2026-01-{i+1:02d}', author=f'Author_{i}')
            self.repository.deposit(experiment)
        
        result = self.repository.preview()
        
        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 3)
        self.assertEqual(len(result.names), 3)
    
    def test_preview_pagination(self):
        """Test preview pagination with startIndex and size."""
        # Deposit 10 experiments
        for i in range(10):
            experiment = self._create_simple_experiment(
                f'Exp_{i}', date=f'2026-01-{i+1:02d}')
            self.repository.deposit(experiment)
        
        # Get page 2 with size 3 (should get items 6, 7, 8)
        result = self.repository.preview(startIndex = 5, size = 3)
        
        self.assertEqual(len(result.IDs), 3)
    
    # Tests for retrieveByID exceptions
    def test_retrieve_by_id_nonexistent_raises_exception(self):
        """
        Test retrieving nonexistent ID raises ExperimentNotFoundException.
        """
        with self.assertRaises(ExperimentNotFoundException):
            self.repository.retrieveByID(999)
    
    def test_associated_contexts_and_parts(self):
        """Test that associated contexts and parts are correctly tracked."""
        experiment = \
            self._create_experiment_with_measurement('Context_Part_Test')
        
        ID = self.repository.deposit(experiment)
        retrieved = self.repository.retrieveByID(ID)
        
        self.assertIn(1, retrieved.associatedContext())
        self.assertIn(10, retrieved.associatedParts())
        self.assertIn(20, retrieved.associatedParts())


if __name__ == '__main__':
    unittest.main()
