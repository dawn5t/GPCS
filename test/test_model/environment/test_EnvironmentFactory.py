#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr  6 21:32:32 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from model.environment.Environment import BaseEnvironment
from model.environment.EnvironmentFactory import BaseEnvironmentFactory
from model.quantity.Measure import BaseMeasure


class TestBaseEnvironmentFactory(unittest.TestCase):
    """
    The test cases for BaseEnvironmentFactory.
    """
    def setUp(self) -> None:
        """Create temporary directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        
        self.sampleFile1 = 'test_samples/Table/Sample3.tsv'
        self.sampleFile2 = 'test_samples/Table/Sample4.tsv'
    
    def tearDown(self) -> None:
        """Clean up after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Tests for createFromLongTableFile()
    def test_create_from_long_file_returns_environment(self):
        """Test creating environment from long format file."""
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        self.assertIsInstance(env, BaseEnvironment)
    
    def test_create_from_long_file_has_correct_conditions(self):
        """Test that long format file creates correct number of conditions."""
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        # File has 4 rows: temperature, pH, light_intensity, oxygen_level
        self.assertEqual(len(env.conditions), 4)
    
    def test_create_from_long_file_has_correct_values(self):
        """
        Test that long format file creates conditions with correct values.
        """
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        # Check specific condition
        temp = env.getCondition('temperature')
        self.assertEqual(temp.value, 37.0)
        self.assertEqual(temp.unit, 'Celsius')
    
    def test_create_from_long_file_missing_unit(self):
        """Test handling of conditions without units in long format."""
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        # pH has no unit (empty string)
        ph = env.getCondition('pH')
        self.assertEqual(ph.unit, '')
    
    def test_create_from_long_file_includes_all_columns(self):
        """Test that all conditions from file are included."""
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        names = env.conditionNames()
        self.assertIn('temperature', names)
        self.assertIn('pH', names)
        self.assertIn('light_intensity', names)
        self.assertIn('oxygen_level', names)
    
    def test_create_from_long_file_empty_units_handled(self):
        """Test that empty units are handled correctly (stored as '')."""
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        # oxygen_level has empty unit in file
        oxygen = env.getCondition('oxygen_level')
        self.assertEqual(oxygen.unit, '')
    
    def test_create_from_long_file_empty_file_raises_error(self):
        """Test creating from empty/nonexistent file raises error."""
        with self.assertRaises(Exception):
            BaseEnvironmentFactory.createFromLongTableFile(
                os.path.join(self.temp_dir, 'nonexistent.tsv')
            )
    
    # Tests for createFromWideTableFile()
    def test_create_from_wide_file_returns_list(self):
        """Test creating from wide format file returns list."""
        envs = BaseEnvironmentFactory.createFromWideTableFile(self.sampleFile2)
        
        self.assertIsInstance(envs, list)
        self.assertEqual(len(envs), 2)  # Two rows in our test file
    
    def test_create_from_wide_file_has_correct_conditions_per_env(self):
        """Test each environment from wide format has correct conditions."""
        envs = BaseEnvironmentFactory.createFromWideTableFile(self.sampleFile2)
        
        for env in envs:
            # temperature, pH, light_intensity
            self.assertEqual(len(env.conditions), 3)
    
    def test_create_from_wide_file_different_values_per_env(self):
        """Test that different rows produce different values."""
        envs = BaseEnvironmentFactory.createFromWideTableFile(self.sampleFile2)
        
        temp1 = envs[0].getCondition('temperature').value
        temp2 = envs[1].getCondition('temperature').value
        
        self.assertNotEqual(temp1, temp2)
    
    def test_create_from_wide_file_has_auto_names(self):
        """Test that environments have auto-generated names."""
        envs = BaseEnvironmentFactory.createFromWideTableFile(self.sampleFile2)
        
        self.assertEqual(envs[0].name, 'condition 1')
        self.assertEqual(envs[1].name, 'condition 2')
    
    def test_create_from_wide_first_env_values(self):
        """Test first environment has correct values."""
        envs = BaseEnvironmentFactory.createFromWideTableFile(self.sampleFile2)
        
        env = envs[0]
        self.assertEqual(env.getCondition('temperature').value, 37.0)
        self.assertEqual(env.getCondition('pH').value, 7.2)
        self.assertEqual(env.getCondition('light_intensity').value, 500)
    
    def test_create_from_wide_second_env_values(self):
        """Test second environment has different values."""
        envs = BaseEnvironmentFactory.createFromWideTableFile(self.sampleFile2)
        
        env = envs[1]
        self.assertEqual(env.getCondition('temperature').value, 30.0)
        self.assertEqual(env.getCondition('pH').value, 8.0)
        self.assertEqual(env.getCondition('light_intensity').value, 1000)
    
    # Tests for dumpToLongTableFile() and round-trip
    def test_dump_and_load_long_format_round_trip(self):
        """Test round-trip serialization in long format."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, '')
        original_env = BaseEnvironment({temp, ph}, name='RoundTrip_Test')
        
        output_file = os.path.join(self.temp_dir, 'output_long.tsv')
        BaseEnvironmentFactory.dumpToLongTableFile(original_env, output_file)
        
        restored_env = \
            BaseEnvironmentFactory.createFromLongTableFile(output_file)
        
        # Check conditions match (ignoring name since dump doesn't include it)
        self.assertEqual(len(restored_env.conditions), 2)
        
        # Verify values
        temp_restored = restored_env.getCondition('temperature')
        self.assertEqual(temp_restored.value, 37.0)
        self.assertEqual(temp_restored.unit, 'Celsius')
    
    def test_dump_to_long_creates_header(self):
        """Test dump creates correct header in long format."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp})
        
        output_file = os.path.join(self.temp_dir, 'header_test.tsv')
        BaseEnvironmentFactory.dumpToLongTableFile(env, output_file)
        
        with open(output_file, 'r') as f:
            header = f.readline().strip()
        
        self.assertEqual(header, 'name\tvalue\tunit')
    
    def test_dump_to_long_formats_values_correctly(self):
        """Test dump formats values and units correctly."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp})
        
        output_file = os.path.join(self.temp_dir, 'format_test.tsv')
        BaseEnvironmentFactory.dumpToLongTableFile(env, output_file)
        
        with open(output_file, 'r') as f:
            lines = f.readlines()
        
        # Skip header, check first data line
        data_line = lines[1].strip().split('\t')
        self.assertEqual(data_line[0], 'temperature')
        self.assertEqual(data_line[1], '37.0')
        self.assertEqual(data_line[2], 'Celsius')
    
    def test_dump_to_long_all_conditions_included(self):
        """Test dump includes all conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, '')
        env = BaseEnvironment({temp, ph})
        
        output_file = os.path.join(self.temp_dir, 'all_conditions.tsv')
        BaseEnvironmentFactory.dumpToLongTableFile(env, output_file)
        
        with open(output_file, 'r') as f:
            lines = f.readlines()
        
        # 1 header line + 2 data lines
        self.assertEqual(len(lines), 3)
    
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
        
        original_envs = [env1, env2]
        
        output_file = os.path.join(self.temp_dir, 'output_wide.tsv')
        BaseEnvironmentFactory.dumpToWideTableFile(original_envs, output_file)
        
        restored_envs = \
            BaseEnvironmentFactory.createFromWideTableFile(output_file)
        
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
        
        output_file = os.path.join(self.temp_dir, 'wide_headers.tsv')
        BaseEnvironmentFactory.dumpToWideTableFile([env1, env2], output_file)
        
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
        
        output_file = os.path.join(self.temp_dir, 'sorted.tsv')
        BaseEnvironmentFactory.dumpToWideTableFile([env], output_file)
        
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
        
        output_file = os.path.join(self.temp_dir, 'missing_conditions.tsv')
        
        # Should not raise error even if env2 misses pH
        BaseEnvironmentFactory.dumpToWideTableFile([env1, env2], output_file)
    
    def test_dump_to_wide_empty_environments_list(self):
        """Test dump handles empty environment list."""
        output_file = os.path.join(self.temp_dir, 'empty_list.tsv')
        
        # Should not raise error, creates empty file with no data
        BaseEnvironmentFactory.dumpToWideTableFile([], output_file)
        
        self.assertTrue(os.path.exists(output_file))
    
    def test_dump_to_wide_all_units_included(self):
        """Test dump includes units for all values."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, '')
        env = BaseEnvironment({temp, ph})
        
        output_file = os.path.join(self.temp_dir, 'with_units.tsv')
        BaseEnvironmentFactory.dumpToWideTableFile([env], output_file)
        
        with open(output_file, 'r') as f:
            lines = f.readlines()
        
        # Data line should have value and unit pairs 
        data_line = lines[1].strip().split('\t')
        # 2 conditions × 2 (value + unit)
        self.assertEqual(len(data_line), 4)
    
    def test_dump_long_handles_empty_environment(self):
        """Test dump long format with empty environment."""
        env = BaseEnvironment()
        
        output_file = os.path.join(self.temp_dir, 'empty_env.tsv')
        BaseEnvironmentFactory.dumpToLongTableFile(env, output_file)
        
        with open(output_file, 'r') as f:
            lines = f.readlines()
        
        # Only header line
        self.assertEqual(len(lines), 1)


if __name__ == '__main__':
    unittest.main()
