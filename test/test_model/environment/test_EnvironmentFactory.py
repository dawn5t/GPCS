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
        self.assertEqual(temp.unit.name, 'Celsius')
    
    def test_create_from_long_file_missing_unit(self):
        """Test handling of conditions without units in long format."""
        env = BaseEnvironmentFactory.createFromLongTableFile(self.sampleFile1)
        
        # pH has no unit (empty string)
        ph = env.getCondition('pH')
        self.assertEqual(ph.unit.name, '')
    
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
        self.assertEqual(oxygen.unit.name, '')
    
    def test_create_from_long_file_empty_file_raises_error(self):
        """Test creating from empty/nonexistent file raises error."""
        with self.assertRaises(Exception):
            BaseEnvironmentFactory.createFromLongTableFile(
                os.path.join(self.temp_dir, 'nonexistent.tsv')
            )
    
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
        self.assertEqual(temp_restored.unit.name, 'Celsius')
    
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
