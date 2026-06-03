#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 11:41:01 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.versioning.Datetime import Date
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from model.experiment.Gene import BaseGene


class TestBaseExperiment(unittest.TestCase):
    """
    The test cases for BaseExperiment.
    """
    # Tests for BaseExperiment.__init__()
    def test_initialization_with_required_params(self):
        """Test creating an experiment with required parameters only."""
        date = Date.fromString('2026-04-09')
        experiment = BaseExperiment(1, 'exp_name', date, 
                                    'author_name')
        
        self.assertEqual(experiment.ID, 1)
        self.assertEqual(experiment.name, 'exp_name')
        self.assertEqual(experiment.date, date)
        self.assertEqual(experiment.author, 'author_name')
        self.assertIsNone(experiment.methodID)
        self.assertIsInstance(experiment.globalEnvironment, BaseEnvironment)
        self.assertIsInstance(experiment.references, ReferenceList)
        self.assertEqual(len(experiment.records), 0)
    
    def test_initialization_with_optional_params(self):
        """Test creating an experiment with all parameters."""
        env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        refs = ReferenceList()
        experiment = BaseExperiment(2, 'full_exp', '', 'author', 
                                    env, 100, refs)
        
        self.assertEqual(experiment.ID, 2)
        self.assertEqual(str(experiment.date), '1970-01-01')
        self.assertEqual(experiment.globalEnvironment, env)
        self.assertEqual(experiment.methodID, 100)
        self.assertEqual(experiment.references, refs)
    
    def test_initialization_default_environment(self):
        """Test that globalEnvironment defaults to empty BaseEnvironment."""
        experiment = BaseExperiment(3, 'test_exp')
        
        self.assertIsInstance(experiment.globalEnvironment, BaseEnvironment)
        self.assertEqual(len(experiment.globalEnvironment.conditions), 0)
    
    def test_initialization_default_references(self):
        """Test that references default to empty ReferenceList."""
        experiment = BaseExperiment(4, 'exp')
        
        self.assertIsInstance(experiment.references, ReferenceList)
        self.assertEqual(len(experiment.references), 0)
    
    # Tests for BaseExperiment.addRecord()
    def test_add_record(self):
        """Test adding a single record to the experiment."""
        gene = BaseGene(1, {10, 20})
        measure = BaseMeasure('signal', 100, 'RFU')
        measurement = BaseMeasurement('m1', measure, 'sample1', 
                                      gene, BaseEnvironment())
        
        experiment = BaseExperiment(1)
        experiment.addRecord(measurement)
        
        self.assertEqual(len(experiment.records), 1)
        self.assertEqual(experiment.records[0], measurement)
    
    def test_add_multiple_records(self):
        """Test adding multiple records to the experiment."""
        gene1 = BaseGene(1, {10})
        gene2 = BaseGene(2, {20})
        measure1 = BaseMeasure('sig', 100, 'RFU')
        measure2 = BaseMeasure('sig', 200, 'RFU')
        
        m1 = BaseMeasurement('m1', measure1, '', gene1)
        m2 = BaseMeasurement('m2', measure2, '', gene2)
        
        experiment = BaseExperiment(2)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        self.assertEqual(len(experiment.records), 2)
    
    def test_add_record_duplicated_id(self):
        """Test that adding a record with duplicate ID raises exception."""
        gene = BaseGene(1, {10})
        measure = BaseMeasure('signal', 100, 'RFU')
        
        m1 = BaseMeasurement('dup_id', measure, '', gene)
        m2 = BaseMeasurement('dup_id', measure.clone(), '', gene)
        
        experiment = BaseExperiment(3)
        experiment.addRecord(m1)
        
        with self.assertRaises(Exception):
            experiment.addRecord(m2)
    
    def test_add_records_with_no_gene(self):
        """Test adding records that have no associated gene."""
        measure = BaseMeasure('blank', 0, 'RFU')
        measurement = BaseMeasurement('m_blank', measure, '')
        
        experiment = BaseExperiment(4)
        experiment.addRecord(measurement)
        
        self.assertEqual(len(experiment.records), 1)
    
    # Tests for BaseExperiment.associatedContext()
    def test_associated_context_empty(self):
        """Test associated contexts for empty experiment."""
        experiment = BaseExperiment(5)
        
        self.assertEqual(experiment.associatedContext(), [])
    
    def test_associated_context_single(self):
        """Test getting context from single record with gene."""
        gene = BaseGene(contextID=1, partIDs={10})
        measure = BaseMeasure('signal', 100)
        measurement = BaseMeasurement('m1', measure, '', gene)
        
        experiment = BaseExperiment(6)
        experiment.addRecord(measurement)
        
        self.assertEqual(experiment.associatedContext(), [1])
    
    def test_associated_context_multiple_dedup(self):
        """Test context deduplication across records."""
        gene1 = BaseGene(contextID=1, partIDs={10})
        gene2 = BaseGene(contextID=2, partIDs={20})
        gene3 = BaseGene(contextID=1, partIDs={30})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure.clone(), '', gene1)
        m2 = BaseMeasurement('m2', measure.clone(), '', gene2)
        m3 = BaseMeasurement('m3', measure.clone(), '', gene3)
        
        experiment = BaseExperiment(7)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        experiment.addRecord(m3)
        
        self.assertEqual(experiment.associatedContext(), [1, 2])
    
    def test_associated_context_with_none_gene(self):
        """Test that records without gene are ignored."""
        gene = BaseGene(contextID=1, partIDs={10})
        measure = BaseMeasure('sig', 100)
        
        m1 = BaseMeasurement('m1', measure.clone(), '', gene)
        m2 = BaseMeasurement('m2', measure.clone(), '')  # no gene
        
        experiment = BaseExperiment(8)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        self.assertEqual(experiment.associatedContext(), [1])
    
    def test_associated_context_preserves_order(self):
        """Test that context order is preserved based on first occurrence."""
        gene1 = BaseGene(contextID=3, partIDs={10})
        gene2 = BaseGene(contextID=1, partIDs={20})
        gene3 = BaseGene(contextID=2, partIDs={30})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure.clone(), '', gene1)
        m2 = BaseMeasurement('m2', measure.clone(), '', gene2)
        m3 = BaseMeasurement('m3', measure.clone(), '', gene3)
        
        experiment = BaseExperiment(9)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        experiment.addRecord(m3)
        
        self.assertEqual(experiment.associatedContext(), [3, 1, 2])
    
    # Tests for BaseExperiment.associatedParts()
    def test_associated_parts_empty(self):
        """Test associated parts for empty experiment."""
        experiment = BaseExperiment(10)
        
        self.assertEqual(experiment.associatedParts(), [])
    
    def test_associated_parts_single_record(self):
        """Test getting parts from single record with gene."""
        gene = BaseGene(contextID=1, partIDs={10, 20})
        measure = BaseMeasure('signal', 100)
        measurement = BaseMeasurement('m1', measure, '', gene)
        
        experiment = BaseExperiment(11)
        experiment.addRecord(measurement)
        
        self.assertEqual(experiment.associatedParts(), [10, 20])
    
    def test_associated_parts_multiple_records_dedup(self):
        """Test part deduplication across multiple records."""
        gene1 = BaseGene(contextID=1, partIDs={10, 20})
        gene2 = BaseGene(contextID=1, partIDs={20, 30})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure.clone(), '', gene1)
        m2 = BaseMeasurement('m2', measure.clone(), '', gene2)
        
        experiment = BaseExperiment(12)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        self.assertEqual(experiment.associatedParts(), [10, 20, 30])
    
    def test_associated_parts_preserves_order(self):
        """Test that part order is preserved based on first occurrence."""
        gene1 = BaseGene(contextID=1, partIDs={10, 30})
        gene2 = BaseGene(contextID=1, partIDs={10, 20})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure.clone(), '', gene1)
        m2 = BaseMeasurement('m2', measure.clone(), '', gene2)
        
        experiment = BaseExperiment(13)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        self.assertEqual(experiment.associatedParts(), [10, 30, 20])
    
    def test_associated_parts_with_none_gene(self):
        """Test that records without gene are ignored."""
        gene = BaseGene(contextID=1, partIDs={10})
        measure = BaseMeasure('sig', 100)
        
        m1 = BaseMeasurement('m1', measure.clone(), '', gene)
        m2 = BaseMeasurement('m2', measure.clone(), '')  # no gene
        
        experiment = BaseExperiment(14)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        self.assertEqual(experiment.associatedParts(), [10])
    
    # Tests for BaseExperiment.getConditionNames()
    def test_get_condition_names_empty(self):
        """Test condition names with no environment data."""
        experiment = BaseExperiment(15)
        
        self.assertEqual(experiment.getConditionNames(), [])
    
    def test_get_condition_names_global_only(self):
        """Test getting condition names from global environment only."""
        global_env = BaseEnvironment({BaseMeasure('temp', 37, 'C'), 
                                      BaseMeasure('pH', 7.0)})
        experiment = BaseExperiment(16, globalEnvironment=global_env)
        
        self.assertEqual(experiment.getConditionNames(), ['pH', 'temp'])
    
    def test_get_condition_names_records_only(self):
        """Test getting condition names from records only."""
        env1 = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        env2 = BaseEnvironment({BaseMeasure('conc', 0.1, 'mM')})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure.clone(), '', None, env1)
        m2 = BaseMeasurement('m2', measure.clone(), '', None, env2)
        
        experiment = BaseExperiment(17)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        self.assertEqual(experiment.getConditionNames(), ['conc', 'temp'])
    
    def test_get_condition_names_mixed(self):
        """Test condition names from global and records combined."""
        global_env = BaseEnvironment({BaseMeasure('strain', 'E coli K12')})
        record_env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure, '', None, record_env)
        
        experiment = BaseExperiment(18, globalEnvironment=global_env)
        experiment.addRecord(m1)
        
        self.assertEqual(experiment.getConditionNames(), ['strain', 'temp'])
    
    def test_get_condition_names_dedup(self):
        """Test that condition names are deduplicated."""
        global_env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        record_env = BaseEnvironment({BaseMeasure('temp', 30, 'C'), 
                                      BaseMeasure('pH', 7.0)})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure, '', None, record_env)
        
        experiment = BaseExperiment(19, globalEnvironment=global_env)
        experiment.addRecord(m1)
        
        self.assertEqual(experiment.getConditionNames(), ['pH', 'temp'])
    
    # Tests for BaseExperiment.getConditions()
    def test_get_conditions_empty_experiment(self):
        """Test getting conditions from empty experiment."""
        experiment = BaseExperiment(20)
        conditions = experiment.getConditions('nonexistent')
        
        self.assertEqual(len(conditions), 0)
    
    def test_get_conditions_from_global_only(self):
        """Test getting conditions from global environment only."""
        global_env = BaseEnvironment({BaseMeasure('temp', 37, 'C'), 
                                      BaseMeasure('pH', 7.5)})
        experiment = BaseExperiment(21, globalEnvironment=global_env)
        conditions = experiment.getConditions('temp')
        
        self.assertEqual(len(conditions), 1)
        temp_measure = list(conditions)[0]
        self.assertEqual(temp_measure.name, 'temp')
        self.assertEqual(temp_measure.value, 37)
    
    def test_get_conditions_from_records_only(self):
        """Test getting conditions from records only."""
        env1 = BaseEnvironment({BaseMeasure('conc', 0.1, 'mM')})
        env2 = BaseEnvironment({BaseMeasure('conc', 0.5, 'mM')})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure.clone(), '', None, env1)
        m2 = BaseMeasurement('m2', measure.clone(), '', None, env2)
        
        experiment = BaseExperiment(22)
        experiment.addRecord(m1)
        experiment.addRecord(m2)
        
        conditions = experiment.getConditions('conc')
        self.assertEqual(len(conditions), 2)
    
    def test_get_conditions_merged(self):
        """Test getting conditions from both global and records."""
        global_env = BaseEnvironment({BaseMeasure('strain', 'K12')})
        record_env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure, '', None, record_env)
        
        experiment = BaseExperiment(23, globalEnvironment=global_env)
        experiment.addRecord(m1)
        
        strain_conditions = experiment.getConditions('strain')
        temp_conditions = experiment.getConditions('temp')
        
        self.assertEqual(len(strain_conditions), 1)
        self.assertEqual(len(temp_conditions), 1)
    
    def test_get_conditions_deduplicated(self):
        """Test that identical conditions are deduplicated."""
        condition = BaseMeasure('buffer', 'PBS')
        global_env = BaseEnvironment({condition})
        record_env = BaseEnvironment({condition})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure, '', None, record_env)
        
        experiment = BaseExperiment(24, globalEnvironment=global_env)
        experiment.addRecord(m1)
        
        conditions = experiment.getConditions('buffer')
        self.assertEqual(len(conditions), 1)
    
    # Tests for BaseExperiment.getRecords()
    def test_get_records_empty(self):
        """Test getting records from empty experiment."""
        experiment = BaseExperiment(25)
        records = experiment.getRecords()
        
        self.assertEqual(records, [])
    
    def test_get_records_returns_copies(self):
        """Test that getRecords returns clones, not original references."""
        gene = BaseGene(1, {10})
        measure = BaseMeasure('signal', 100)
        measurement = BaseMeasurement('m1', measure, '', gene)
        
        experiment = BaseExperiment(26)
        experiment.addRecord(measurement)
        
        records = experiment.getRecords()
        self.assertEqual(len(records), 1)
        self.assertIsNot(records[0], measurement)
        self.assertEqual(records[0], measurement)
    
    def test_get_records_with_global_environment(self):
        """
        Test that global env is merged when attachingGlobalEnvironment=True.
        """
        global_env = BaseEnvironment({BaseMeasure('global_temp', 37, 'C')})
        record_env = BaseEnvironment({BaseMeasure('record_temp', 25, 'C')})
        
        measure = BaseMeasure('sig', 100)
        m1 = BaseMeasurement('m1', measure, '', None, record_env)
        
        experiment = BaseExperiment(27, globalEnvironment=global_env)
        experiment.addRecord(m1)
        
        records = experiment.getRecords(attachingGlobalEnvironment=True)
        self.assertEqual(len(records), 1)
        
        merged_names = set(records[0].environment.conditionNames())
        self.assertIn('global_temp', merged_names)
        self.assertIn('record_temp', merged_names)
    
    def test_get_records_modify_copy_not_original(self):
        """
        Test that modifications to returned records don't affect the original.
        """
        gene = BaseGene(1, {10})
        measure = BaseMeasure('signal', 100)
        measurement = BaseMeasurement('m1', measure, '', gene)
        
        experiment = BaseExperiment(28)
        experiment.addRecord(measurement)
        
        records = experiment.getRecords()
        _ = records[0].gene
        
        del records[:]
        
        self.assertEqual(len(experiment.records), 1)


if __name__ == '__main__':
    unittest.main()
