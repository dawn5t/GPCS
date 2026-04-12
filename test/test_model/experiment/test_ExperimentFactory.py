#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 16:59:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
from unittest.mock import MagicMock
import shutil
import tempfile
import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from model.experiment.Gene import BaseGene
from model.experiment.Measurement import BaseMeasurement
from model.experiment.Experiment import BaseExperiment
from model.experiment.ExperimentFactory import BaseExperimentFactory
from model.experiment.ExperimentException import \
    ContextIdsNotFoundException, PartIdsNotFoundException, \
    ContextNamesNotFoundException, PartNamesNotFoundException


class TestBaseExperimentFactory(unittest.TestCase):
    """
    The test cases for BaseExperimentFactory.
    """
    def setUp(self) -> None:
        self.sampleFile1 = 'test_samples/CSV/Sample.csv'
        self.sampleFile2 = 'test_samples/XTSV/Sample.xtsv'
    
    def tearDown(self) -> None:
        pass
    
    # Tests for __init__()
    def test_initialization_default_mappers(self):
        """Test that mappers are None by default."""
        factory = BaseExperimentFactory()
        
        self.assertIsNone(factory.contextMapper)
        self.assertIsNone(factory.partMapper)
    
    # Tests for setContextMapper() and setPartMapper()
    def test_set_context_mapper(self):
        """Test setting context mapper."""
        factory = BaseExperimentFactory()
        mock_mapper = MagicMock()
        
        factory.setContextMapper(mock_mapper)
        
        self.assertEqual(factory.contextMapper, mock_mapper)
    
    def test_set_part_mapper(self):
        """Test setting part mapper."""
        factory = BaseExperimentFactory()
        mock_mapper = MagicMock()
        
        factory.setPartMapper(mock_mapper)
        
        self.assertEqual(factory.partMapper, mock_mapper)
    
    def test_set_both_mappers(self):
        """Test setting both mappers."""
        factory = BaseExperimentFactory()
        context_mapper = MagicMock()
        part_mapper = MagicMock()
        
        factory.setContextMapper(context_mapper)
        factory.setPartMapper(part_mapper)
        
        self.assertEqual(factory.contextMapper, context_mapper)
        self.assertEqual(factory.partMapper, part_mapper)
    
    # Tests for regularizeMeasurements()
    def test_regularize_measurements_without_mappers(self):
        """Test regularize without mappers uses check methods."""
        factory = BaseExperimentFactory()
        mock_repo = MagicMock()
        factory.contextRepository = mock_repo
        mock_repo.exists.return_value = True
        
        gene = BaseGene(1, {10})
        measurements = [BaseMeasurement('m1', BaseMeasure('sig', 100), 
                                        sampleID = '', gene = gene)]
        
        result = factory.regularizeMeasurements(measurements)
        
        self.assertEqual(result, measurements)
    
    def test_regularize_measurements_with_context_mapper(self):
        """Test regularize with context name to ID conversion."""
        factory = BaseExperimentFactory()
        mock_context_mapper = MagicMock()
        mock_context_mapper.searchByName.return_value = [42]
        factory.contextMapper = mock_context_mapper
        
        gene = BaseGene('context_name', set())
        measurements = [BaseMeasurement('m1', BaseMeasure('sig', 100), 
                                        sampleID = '', gene = gene)]
        
        factory.regularizeMeasurements(measurements)
        
        self.assertEqual(measurements[0].gene.contextID, 42)
    
    def test_regularize_measurements_with_context_mapper_not_found(self):
        """Test regularize raises exception when context not found."""
        factory = BaseExperimentFactory()
        mock_context_mapper = MagicMock()
        mock_context_mapper.searchByName.return_value = []
        factory.contextMapper = mock_context_mapper
        
        gene = BaseGene('nonexistent', set())
        measurements = [BaseMeasurement('m1', BaseMeasure('sig', 100), 
                                        sampleID = '', gene = gene)]
        
        with self.assertRaises(ContextNamesNotFoundException):
            factory.regularizeMeasurements(measurements)
    
    def test_regularize_measurements_with_part_mapper(self):
        """Test regularize with part name to ID conversion."""
        factory = BaseExperimentFactory()
        mock_context_mapper = MagicMock()
        mock_context_mapper.searchByName.return_value = [1]
        factory.contextMapper = mock_context_mapper
        
        mock_part_mapper = MagicMock()
        mock_part_mapper.searchByName.side_effect = [[100], [200]]
        factory.partMapper = mock_part_mapper
        
        gene = BaseGene(1, {'partA', 'partB'})
        measurements = [BaseMeasurement('m1', BaseMeasure('sig', 100), 
                                        sampleID = '', gene = gene)]
        
        factory.regularizeMeasurements(measurements)
        
        self.assertEqual(measurements[0].gene.partIDs, {100, 200})
    
    def test_regularize_measurements_with_part_mapper_not_found(self):
        """Test regularize raises exception when part not found."""
        factory = BaseExperimentFactory()
        mock_context_mapper = MagicMock()
        mock_context_mapper.searchByName.return_value = [1]
        factory.contextMapper = mock_context_mapper
        
        mock_part_mapper = MagicMock()
        mock_part_mapper.searchByName.return_value = []
        factory.partMapper = mock_part_mapper
        
        gene = BaseGene(1, {'nonexistent'})
        measurements = [BaseMeasurement('m1', BaseMeasure('sig', 100), 
                                        sampleID = '', gene = gene)]
        
        with self.assertRaises(PartNamesNotFoundException):
            factory.regularizeMeasurements(measurements)
    
    # Tests for createFromCsvFile() - using sample file
    def test_create_from_csv_file_basic(self):
        """Test using existing CSV sample file."""
        factory = BaseExperimentFactory()
        
        mock_repo = MagicMock()
        factory.contextRepository = mock_repo
        mock_repo.exists.return_value = True
        
        experiment = factory.createFromCsvFile(
            self.sampleFile1, 
            targetColumnNames=['Measure1', 'Measure2'],
            conditionColumnNames=['Addition:Antibiotics'],
            globalConditionNames=['Time'],
            partColumnNames=['Part:Promoter'],
            contextColumnName=None,
            recordIdColumnName='ID',
            sampleIdColumnName='Sample'
        )
        
        self.assertIsNotNone(experiment)
        self.assertIsInstance(experiment, BaseExperiment)
    
    def test_create_from_csv_file_with_global_conditions(self):
        """Test creating experiment with global conditions from CSV."""        
        factory = BaseExperimentFactory()
        
        mock_repo = MagicMock()
        factory.contextRepository = mock_repo
        mock_repo.exists.return_value = True
        
        experiment = factory.createFromCsvFile(
            self.sampleFile1,
            targetColumnNames=['Measure1', 'Measure2'],
            conditionColumnNames=['Addition:Antibiotics'],
            globalConditionNames=['Time'],
            partColumnNames=['Part:Promoter']
        )
        
        self.assertEqual(len(experiment.globalEnvironment.conditions), 1)
    
    def test_create_from_csv_file_nonexistent(self):
        """Test that nonexistent CSV raises FileNotFoundError."""
        factory = BaseExperimentFactory()
        
        with self.assertRaises(FileNotFoundError):
            factory.createFromCsvFile('nonexistent.csv',
                                      targetColumnNames = ['target'],
                                      conditionColumnNames = [],
                                      globalConditionNames = [],
                                      partColumnNames = [])
    
    # Tests for createFromXtsvFile() - using sample file
    def test_create_from_xtsv_file_basic(self):
        """Test creating experiment from XTSV sample file with minimal config."""        
        factory = BaseExperimentFactory()
        
        # Include a condition table to avoid KeyError for empty conditions
        experiment = factory.createFromXtsvFile(
            self.sampleFile2,
            targetTableNames=['Measure1'],
            conditionTableNames=['Part:Promoter'],
            globalConditionNames=[],
            partTableNames=[],
            contextTableName=None,
            sampleIdTableName=None
        )
        
        self.assertIsNotNone(experiment)
        self.assertIsInstance(experiment, BaseExperiment)
    
    def test_create_from_xtsv_file_with_global_condition(self):
        """Test creating experiment with AUTHOR as global condition."""        
        factory = BaseExperimentFactory()
        
        experiment = factory.createFromXtsvFile(
            self.sampleFile2,
            targetTableNames=['Measure1'],
            conditionTableNames=['Part:Promoter'],
            globalConditionNames=['AUTHOR'],
            partTableNames=[],
            contextTableName=None,
            sampleIdTableName=None
        )
        
        self.assertEqual(len(experiment.globalEnvironment.conditions), 1)
    
    def test_create_from_xtsv_file_nonexistent(self):
        """Test that nonexistent XTSV raises FileNotFoundError."""
        factory = BaseExperimentFactory()
        
        with self.assertRaises(FileNotFoundError):
            factory.createFromXtsvFile('nonexistent.xtsv',
                                       targetTableNames = ['target'],
                                       conditionTableNames = [],
                                       globalConditionNames = [])


if __name__ == '__main__':
    unittest.main()
