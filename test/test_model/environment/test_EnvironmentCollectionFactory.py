#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun May  3 19:20:45 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from model.environment.Environment import BaseEnvironment
from model.environment.EnvironmentCollection import EnvironmentList
from model.environment.EnvironmentCollectionFactory import EnvironmentListFactory
from model.quantity.Measure import BaseMeasure


class TestEnvironmentListFactory(unittest.TestCase):
    """
    The test cases for EnvironmentListFactory.
    """
    def setUp(self) -> None:
        """Create temporary directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        
        self.sampleFile = 'test_samples/Table/Sample4.tsv'
    
    def tearDown(self) -> None:
        """Clean up after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Tests for createFromWideTableFile()
    def test_create_from_wide_file_returns_list(self):
        """Test creating from wide format file returns EnvironmentList."""
        envs = EnvironmentListFactory.createFromWideTableFile(self.sampleFile)
        
        self.assertIsInstance(envs, EnvironmentList)
        self.assertEqual(len(envs), 2)  # Two rows in our test file
    
    def test_create_from_wide_file_has_correct_conditions_per_env(self):
        """Test each environment from wide format has correct conditions."""
        envs = EnvironmentListFactory.createFromWideTableFile(self.sampleFile)
        
        for env in envs:
            # temperature, pH, light_intensity
            self.assertEqual(len(env.conditions), 3)
    
    def test_create_from_wide_file_different_values_per_env(self):
        """Test that different rows produce different values."""
        envs = EnvironmentListFactory.createFromWideTableFile(self.sampleFile)
        
        temp1 = envs[0].getCondition('temperature').value
        temp2 = envs[1].getCondition('temperature').value
        
        self.assertNotEqual(temp1, temp2)
    
    def test_create_from_wide_file_has_auto_names(self):
        """Test that environments have auto-generated names."""
        envs = EnvironmentListFactory.createFromWideTableFile(self.sampleFile)
        
        self.assertEqual(envs[0].name, 'condition 1')
        self.assertEqual(envs[1].name, 'condition 2')
    
    def test_create_from_wide_first_env_values(self):
        """Test first environment has correct values."""
        envs = EnvironmentListFactory.createFromWideTableFile(self.sampleFile)
        
        env = envs[0]
        self.assertEqual(env.getCondition('temperature').value, 37.0)
        self.assertEqual(env.getCondition('pH').value, 7.2)
        self.assertEqual(env.getCondition('light_intensity').value, 500)
    
    def test_create_from_wide_second_env_values(self):
        """Test second environment has different values."""
        envs = EnvironmentListFactory.createFromWideTableFile(self.sampleFile)
        
        env = envs[1]
        self.assertEqual(env.getCondition('temperature').value, 30.0)
        self.assertEqual(env.getCondition('pH').value, 8.0)
        self.assertEqual(env.getCondition('light_intensity').value, 1000)
    
    # Tests for dumpToWideTableFile() and round-trip
    def test_dump_and_load_wide_format_round_trip(self):
        """Test round-trip serialization in wide format."""
        env1 = BaseEnvironment({
            BaseMeasure('temperature', 37.0, 'Celsius'),
            BaseMeasure('pH', 7.2, '')
        }, name='Condition_1')
        
        env2 = BaseEnvironment({
            BaseMeasure('temperature', 30.0, 'Celsius'),
            BaseMeasure('pH', 8.0, '')
        }, name='Condition_2')
        
        original_envs = EnvironmentList([env1, env2])
        
        output_file = os.path.join(self.temp_dir, 'output_wide.tsv')
        EnvironmentListFactory.dumpToWideTableFile(original_envs, output_file)
        
        restored_envs = \
            EnvironmentListFactory.createFromWideTableFile(output_file)
        
        # Should restore 2 environments
        self.assertEqual(len(restored_envs), 2)
        
        # Check first environment values match
        temp1 = restored_envs[0].getCondition('temperature').value
        self.assertEqual(temp1, 37.0)
    
    def test_dump_to_wide_creates_headers(self):
        """Test dump creates correct headers in wide format."""
        # Both environments must have the same conditions for wide format
        env1 = BaseEnvironment({
            BaseMeasure('temperature', 37.0, 'Celsius'),
            BaseMeasure('pH', 7.2, '')
        })
        env2 = BaseEnvironment({
            BaseMeasure('temperature', 30.0, 'Celsius'),
            BaseMeasure('pH', 8.0, '')
        })
        
        environments = EnvironmentList([env1, env2])
        output_file = os.path.join(self.temp_dir, 'wide_headers.tsv')
        EnvironmentListFactory.dumpToWideTableFile(environments, output_file)
        
        with open(output_file, 'r') as f:
            header = f.readline().strip()
        
        # Check that headers include name and unit(name) pairs
        self.assertIn('temperature', header)
        self.assertIn('unit(temperature)', header)
        self.assertIn('pH', header)
        self.assertIn('unit(pH)', header)
    
    def test_dump_to_wide_sorted_measure_names(self):
        """Test wide format uses sorted measure names."""
        env = BaseEnvironment({
            BaseMeasure('zebra', 1.0, ''),
            BaseMeasure('apple', 2.0, '')
        })
        
        environments = EnvironmentList([env])
        output_file = os.path.join(self.temp_dir, 'sorted.tsv')
        EnvironmentListFactory.dumpToWideTableFile(environments, output_file)
        
        with open(output_file, 'r') as f:
            header = f.readline().strip()
        
        # apple should come before zebra in sorted order
        apple_pos = header.find('apple')
        zebra_pos = header.find('zebra')
        self.assertLess(apple_pos, zebra_pos)
    
    def test_dump_to_wide_handles_missing_conditions(self):
        """Test wide format handles missing conditions in some environments."""
        # First environment has all conditions, second is missing pH
        env1 = BaseEnvironment({
            BaseMeasure('temperature', 37.0, 'Celsius'),
            BaseMeasure('pH', 7.2, '')
        })
        env2 = BaseEnvironment({
            BaseMeasure('temperature', 30.0, 'Celsius')
            # Missing pH - this will cause issues in current implementation
        })
        
        environments = EnvironmentList([env1, env2])
        output_file = os.path.join(self.temp_dir, 'missing_conditions.tsv')
        
        # Should not raise error even if env2 misses pH
        EnvironmentListFactory.dumpToWideTableFile(environments, output_file)
    
    def test_dump_to_wide_empty_environments_list(self):
        """Test dump handles empty environment list."""
        environments = EnvironmentList()
        output_file = os.path.join(self.temp_dir, 'empty_list.tsv')
        
        # Should not raise error, creates empty file with no data
        EnvironmentListFactory.dumpToWideTableFile(environments, output_file)
        
        self.assertTrue(os.path.exists(output_file))
    
    def test_dump_to_wide_all_units_included(self):
        """Test dump includes units for all values."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, '')
        env = BaseEnvironment({temp, ph})
        
        environments = EnvironmentList([env])
        output_file = os.path.join(self.temp_dir, 'with_units.tsv')
        EnvironmentListFactory.dumpToWideTableFile(environments, output_file)
        
        with open(output_file, 'r') as f:
            lines = f.readlines()
        
        # Data line should have value and unit pairs 
        data_line = lines[1].strip().split('\t')
        # 2 conditions * 2 (value + unit)
        self.assertEqual(len(data_line), 4)


if __name__ == '__main__':
    unittest.main()
