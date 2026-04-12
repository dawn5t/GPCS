#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 11:42:04 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.environment.Environment import BaseEnvironment
from model.experiment.Gene import BaseGene
from model.experiment.Measurement import BaseMeasurement
from model.quantity.Measure import BaseMeasure


class TestBaseMeasurement(unittest.TestCase):
    """
    The test cases for BaseMeasurement.
    """
    # Tests for BaseMeasurement.__init__()
    def test_initialization_with_required_params(self):
        """Test creating a measurement with required parameters only."""
        measure = BaseMeasure('signal', 100, 'RFU')
        measurement = BaseMeasurement('m1', measure)
        
        self.assertEqual(measurement.ID, 'm1')
        self.assertEqual(measurement.result, measure)
        self.assertEqual(measurement.sampleID, '')
        self.assertIsNone(measurement.gene)
        self.assertIsInstance(measurement.environment, BaseEnvironment)
    
    def test_initialization_with_all_params(self):
        """Test creating a measurement with all parameters."""
        measure = BaseMeasure('signal', 100, 'RFU')
        gene = BaseGene(1, {10, 20})
        env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        
        measurement = BaseMeasurement('m1', measure, 'sample1', gene, env)
        
        self.assertEqual(measurement.ID, 'm1')
        self.assertEqual(measurement.sampleID, 'sample1')
        self.assertEqual(measurement.gene, gene)
        self.assertEqual(measurement.environment, env)
    
    def test_initialization_default_environment(self):
        """Test that environment defaults to empty BaseEnvironment."""
        measure = BaseMeasure('signal', 100)
        measurement = BaseMeasurement('m1', measure)
        
        self.assertIsInstance(measurement.environment, BaseEnvironment)
        self.assertEqual(len(measurement.environment.conditions), 0)
    
    def test_initialization_without_gene(self):
        """Test creating a measurement without gene."""
        measure = BaseMeasure('signal', 100)
        measurement = BaseMeasurement('blank', measure, 'control')
        
        self.assertIsNone(measurement.gene)
    
    # Tests for BaseMeasurement.__eq__()
    def test_equality_same_measurement(self):
        """Test equality between identical measurements."""
        measure = BaseMeasure('signal', 100, 'RFU')
        gene = BaseGene(1, {10})
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        
        m1 = BaseMeasurement('m1', measure.clone(), 'sample1', gene, env)
        m2 = BaseMeasurement('m1', measure, 'sample1', gene, env)
        
        self.assertEqual(m1, m2)
    
    def test_equality_different_id(self):
        """Test inequality when ID differs - actually ID is not compared."""
        measure = BaseMeasure('signal', 100)
        gene = BaseGene(1, {10})
        
        m1 = BaseMeasurement('m1', measure.clone(), '', gene)
        m2 = BaseMeasurement('m2', measure, '', gene)
        
        self.assertEqual(m1, m2)
    
    def test_equality_different_gene(self):
        """Test inequality when gene differs."""
        measure = BaseMeasure('signal', 100)
        gene1 = BaseGene(1, {10})
        gene2 = BaseGene(2, {10})
        
        m1 = BaseMeasurement('m1', measure.clone(), '', gene1)
        m2 = BaseMeasurement('m1', measure, '', gene2)
        
        self.assertNotEqual(m1, m2)
    
    def test_equality_different_sample_id(self):
        """Test inequality when sampleID differs."""
        measure = BaseMeasure('signal', 100)
        gene = BaseGene(1, {10})
        
        m1 = BaseMeasurement('m1', measure.clone(), 'sample_a', gene)
        m2 = BaseMeasurement('m1', measure, 'sample_b', gene)
        
        self.assertNotEqual(m1, m2)
    
    def test_equality_different_result(self):
        """Test inequality when result differs."""
        measure1 = BaseMeasure('signal', 100, 'RFU')
        measure2 = BaseMeasure('signal', 200, 'RFU')
        gene = BaseGene(1, {10})
        
        m1 = BaseMeasurement('m1', measure1, '', gene)
        m2 = BaseMeasurement('m1', measure2, '', gene)
        
        self.assertNotEqual(m1, m2)
    
    def test_equality_different_environment(self):
        """Test inequality when environment differs."""
        measure = BaseMeasure('signal', 100)
        gene = BaseGene(1, {10})
        env1 = BaseEnvironment({BaseMeasure('temp', 37)})
        env2 = BaseEnvironment({BaseMeasure('temp', 30)})
        
        m1 = BaseMeasurement('m1', measure.clone(), '', gene, env1)
        m2 = BaseMeasurement('m1', measure, '', gene, env2)
        
        self.assertNotEqual(m1, m2)
    
    def test_equality_none_gene(self):
        """Test equality with None gene."""
        measure = BaseMeasure('signal', 100)
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        
        m1 = BaseMeasurement('m1', measure.clone(), 'blank', None, env)
        m2 = BaseMeasurement('m1', measure, 'blank', None, env)
        
        self.assertEqual(m1, m2)
    
    def test_equality_not_base_measurement(self):
        """Test inequality with non-BaseMeasurement object."""
        measure = BaseMeasure('signal', 100)
        m1 = BaseMeasurement('m1', measure)
        
        self.assertNotEqual(m1, 123)
        self.assertNotEqual(m1, 'string')
        self.assertNotEqual(m1, None)
    
    # Tests for BaseMeasurement.clone()
    def test_clone_creates_copy(self):
        """Test that clone creates a new instance."""
        measure = BaseMeasure('signal', 100)
        gene = BaseGene(1, {10})
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        
        m1 = BaseMeasurement('m1', measure, 'sample1', gene, env)
        cloned_m = m1.clone()
        
        self.assertIsNot(cloned_m, m1)
        self.assertEqual(cloned_m, m1)
    
    def test_clone_preserves_all_fields(self):
        """Test that clone preserves all fields."""
        measure = BaseMeasure('signal', 250, 'RFU')
        gene = BaseGene(1, {10, 20})
        env = BaseEnvironment({BaseMeasure('pH', 7.5)})
        
        m1 = BaseMeasurement('test_m', measure, 'sample_test', gene, env)
        cloned_m = m1.clone()
        
        self.assertEqual(cloned_m.ID, 'test_m')
        self.assertEqual(cloned_m.sampleID, 'sample_test')
        self.assertIsNot(cloned_m.gene, gene)
        self.assertEqual(cloned_m.gene.contextID, 1)
        self.assertIsNot(cloned_m.environment, env)
    
    def test_clone_independent_result(self):
        """Test that cloned measurement has independent result."""
        measure = BaseMeasure('signal', 100, 'RFU')
        m1 = BaseMeasurement('m1', measure)
        cloned_m = m1.clone()
        
        cloned_m.result.value = 999
        
        self.assertNotEqual(m1, cloned_m)
    
    def test_clone_independent_gene(self):
        """Test that cloned measurement has independent gene."""
        measure = BaseMeasure('signal', 100)
        gene = BaseGene(1, {10})
        m1 = BaseMeasurement('m1', measure, '', gene)
        cloned_m = m1.clone()
        
        cloned_m.gene.contextID = 999
        
        self.assertNotEqual(m1, cloned_m)
    
    def test_clone_independent_environment(self):
        """Test that cloned measurement has independent environment."""
        measure = BaseMeasure('signal', 100)
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        m1 = BaseMeasurement('m1', measure, '', None, env)
        cloned_m = m1.clone()
        
        for condition in cloned_m.environment.conditions:
            if condition.name == 'temp':
                condition.value = 999
        
        self.assertNotEqual(m1, cloned_m)
    
    def test_clone_empty_measurement(self):
        """Test cloning measurement with minimal data."""
        measure = BaseMeasure('signal', 100)
        m1 = BaseMeasurement('m1', measure)
        
        cloned_m = m1.clone()
        
        self.assertEqual(cloned_m, m1)
        self.assertIsNone(cloned_m.gene)
    
    def test_clone_without_gene(self):
        """Test cloning measurement that has no gene."""
        measure = BaseMeasure('signal', 100)
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        
        m1 = BaseMeasurement('m1', measure, '', None, env)
        cloned_m = m1.clone()
        
        self.assertIsNone(cloned_m.gene)


if __name__ == '__main__':
    unittest.main()
