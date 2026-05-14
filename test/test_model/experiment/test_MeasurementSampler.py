#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon May 11 19:11:58 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.environment.Environment import BaseEnvironment
from model.experiment.Gene import BaseGene
from model.experiment.Measurement import BaseMeasurement
from model.experiment.MeasurementSampler import \
    BaseSampler, BaseMeasurementSampler
from model.quantity.Measure import BaseMeasure


class TestBaseSampler(unittest.TestCase):
    """
    The test cases for BaseSampler.
    """
    # Tests for BaseSampler.group()
    def test_group_with_samples(self):
        """Test grouping samples returns correct structure."""
        sampler = BaseSampler()
        samples = ['sample_a', 'sample_b', 'sample_c']
        
        result = sampler.group(samples)
        
        self.assertEqual(len(result), 3)
        self.assertIn('0', result)
        self.assertIn('1', result)
        self.assertIn('2', result)
        self.assertEqual(result['0'], ['sample_a'])
        self.assertEqual(result['1'], ['sample_b'])
        self.assertEqual(result['2'], ['sample_c'])
    
    def test_group_with_empty_list(self):
        """Test grouping empty list returns empty dict."""
        sampler = BaseSampler()
        
        result = sampler.group([])
        
        self.assertEqual(result, {})
    
    def test_group_with_single_sample(self):
        """Test grouping single sample."""
        sampler = BaseSampler()
        samples = ['only_sample']
        
        result = sampler.group(samples)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result['0'], ['only_sample'])

class TestBaseMeasurementSampler(unittest.TestCase):
    """
    The test cases for BaseMeasurementSampler.
    """
    # Tests for BaseMeasurementSampler.group()
    def test_group_by_sample_id(self):
        """Test grouping measurements by sampleID."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        measure2 = BaseMeasure('signal', 150, 'RFU')
        measure3 = BaseMeasure('signal', 120, 'RFU')
        
        m1 = BaseMeasurement('m1', measure1, 'sample_a')
        m2 = BaseMeasurement('m2', measure2, 'sample_b')
        m3 = BaseMeasurement('m3', measure3, 'sample_a')
        
        samples = [m1, m2, m3]
        result = sampler.group(samples)
        
        self.assertEqual(len(result), 2)
        
        sample_a_key = [X for X in result.keys() if X == 'sample_a'][0]
        sample_b_key = [X for X in result.keys() if X == 'sample_b'][0]
        
        self.assertEqual(len(result[sample_a_key]), 2)
        self.assertEqual(len(result[sample_b_key]), 1)
    
    def test_group_by_sample_id_single(self):
        """Test grouping measurements with a single sampleID."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        measure2 = BaseMeasure('signal', 150, 'RFU')
        
        m1 = BaseMeasurement('m1', measure1, 'sample_a')
        m2 = BaseMeasurement('m2', measure2, 'sample_a')
        
        result = sampler.group([m1, m2])
        
        self.assertEqual(len(result), 1)
        sample_a_key = [X for X in result.keys() if X == 'sample_a'][0]
        self.assertEqual(len(result[sample_a_key]), 2)
    
    def test_group_by_empty_list(self):
        """Test grouping empty list returns empty dict."""
        sampler = BaseMeasurementSampler()
        
        result = sampler.group([])
        
        self.assertEqual(result, {})
    
    # Tests for BaseMeasurementSampler.groupByEnvironment()
    def test_group_by_environment_different_envs(self):
        """Test grouping measurements by different environments."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        measure2 = BaseMeasure('signal', 150, 'RFU')
        measure3 = BaseMeasure('signal', 120, 'RFU')
        
        env1 = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        env2 = BaseEnvironment({BaseMeasure('temp', 42, 'C')})
        
        m1 = BaseMeasurement('m1', measure1, '', None, env1.clone())
        m2 = BaseMeasurement('m2', measure2, '', None, env2.clone())
        m3 = BaseMeasurement('m3', measure3, '', None, env1.clone())
        
        result = sampler.groupByEnvironment([m1, m2, m3])
        
        self.assertEqual(len(result), 2)
    
    def test_group_by_environment_same_env(self):
        """Test grouping measurements with same environment."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        measure2 = BaseMeasure('signal', 150, 'RFU')
        
        env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        
        m1 = BaseMeasurement('m1', measure1, '', None, env.clone())
        m2 = BaseMeasurement('m2', measure2, '', None, env.clone())
        
        result = sampler.groupByEnvironment([m1, m2])
        
        self.assertEqual(len(result), 1)
    
    def test_group_by_environment_empty(self):
        """Test grouping empty list by environment."""
        sampler = BaseMeasurementSampler()
        
        result = sampler.groupByEnvironment([])
        
        self.assertEqual(result, {})
    
    # Tests for BaseMeasurementSampler.sampleEnvironmentalBackground()
    def test_sample_environmental_background_no_references(self):
        """Test with empty references returns all samples."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        measure2 = BaseMeasure('signal', 150, 'RFU')
        
        m1 = BaseMeasurement('m1', measure1, '', None)
        m2 = BaseMeasurement('m2', measure2, '', None)
        
        result = sampler.sampleEnvironmentalBackground([m1, m2], [])
        
        self.assertEqual(len(result), 2)
    
    def test_sample_environmental_background_differs_from_common(self):
        """Test sample with condition differing from common environment."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        ref_env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        sample_env = BaseEnvironment({BaseMeasure('temp', 42, 'C')})
        
        ref = BaseMeasurement('ref', BaseMeasure('sig', 50), '', None, 
                              ref_env.clone())
        sample = BaseMeasurement('sample', measure1, '', None, 
                                 sample_env.clone())
        
        result = sampler.sampleEnvironmentalBackground([sample], [ref])
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], sample)
    
    def test_sample_environmental_background_missing_condition(self):
        """Test sample missing diversified conditions."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        ref_env1 = BaseEnvironment({BaseMeasure('temp', 37, 'C'), 
                                    BaseMeasure('pH', 7.0)})
        ref_env2 = BaseEnvironment({BaseMeasure('temp', 42, 'C'), 
                                    BaseMeasure('pH', 7.0)})
        
        sample_env = BaseEnvironment({BaseMeasure('pH', 7.0)})
        
        ref1 = BaseMeasurement('ref1', BaseMeasure('sig', 50), '', None, 
                               ref_env1.clone())
        ref2 = BaseMeasurement('ref2', BaseMeasure('sig', 60), '', None, 
                               ref_env2.clone())
        sample = BaseMeasurement('sample', measure1, '', None, 
                                 sample_env.clone())
        
        result = sampler.sampleEnvironmentalBackground([sample], [ref1, ref2])
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], sample)
    
    # Tests for BaseMeasurementSampler.sampleGeneticBackground()
    def test_sample_genetic_background_no_references(self):
        """Test with empty references returns all samples."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        gene = BaseGene(1, {10, 20})
        
        m1 = BaseMeasurement('m1', measure1, '', gene)
        
        result = sampler.sampleGeneticBackground([m1], [])
        
        self.assertEqual(len(result), 1)
    
    def test_sample_genetic_background_no_gene_in_reference(self):
        """Test with reference having no gene returns empty list."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        ref = BaseMeasurement('ref', BaseMeasure('sig', 50), '', None)
        sample = BaseMeasurement('sample', measure1, '', None)
        
        result = sampler.sampleGeneticBackground([sample], [ref])
        
        self.assertEqual(result, [])
    
    def test_sample_genetic_background_different_context(self):
        """Test sample with different contextID is background."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        ref_gene = BaseGene(1, {10, 20})
        sample_gene = BaseGene(2, {30, 40})
        
        ref = BaseMeasurement('ref', BaseMeasure('sig', 50), '', ref_gene)
        sample = BaseMeasurement('sample', measure1, '', sample_gene)
        
        result = sampler.sampleGeneticBackground([sample], [ref])
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].gene.contextID, 2)
    
    def test_sample_genetic_background_with_common_parts(self):
        """Test sample with common parts is not background."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        ref_gene = BaseGene(1, {10, 20})
        sample_gene = BaseGene(1, {10, 30})
        
        ref = BaseMeasurement('ref', BaseMeasure('sig', 50), '', ref_gene)
        sample = BaseMeasurement('sample', measure1, '', sample_gene)
        
        result = sampler.sampleGeneticBackground([sample], [ref])
        
        self.assertEqual(len(result), 0)
    
    def test_sample_genetic_background_no_gene_in_sample(self):
        """Test sample with no gene is background."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        ref_gene = BaseGene(1, {10, 20})
        
        ref = BaseMeasurement('ref', BaseMeasure('sig', 50), '', ref_gene)
        sample = BaseMeasurement('sample', measure1, '', None)
        
        result = sampler.sampleGeneticBackground([sample], [ref])
        
        self.assertEqual(len(result), 1)
        self.assertIsNone(result[0].gene)
    
    # Tests for BaseMeasurementSampler.sampleBackground()
    def test_sample_background_no_references(self):
        """Test with empty references returns all samples."""
        sampler = BaseMeasurementSampler()
        
        measure1 = BaseMeasure('signal', 100, 'RFU')
        
        m1 = BaseMeasurement('m1', measure1, '', None)
        
        result = sampler.sampleBackground([m1], [])
        
        self.assertEqual(len(result), 1)
    
    def test_sample_background_filtering(self):
        """Test background samples are properly filtered."""
        sampler = BaseMeasurementSampler()
        
        gene_a = BaseGene(1, {10, 20})
        gene_b = BaseGene(2, {30, 40})
        
        ref_env = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        sample_env = BaseEnvironment({BaseMeasure('temp', 42, 'C')})
        
        ref = BaseMeasurement('ref', BaseMeasure('sig', 50), '', gene_a, 
                              ref_env.clone())
        bg_sample = BaseMeasurement('bg', BaseMeasure('sig', 10), '', 
                                    gene_b, sample_env.clone())
        
        result = sampler.sampleBackground([bg_sample], [ref])
        
        self.assertEqual(len(result), 1)


if __name__ == '__main__':
    unittest.main()
