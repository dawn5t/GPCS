#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 21:33:45 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from model.method.Operation import BaseOperatingStep, BaseOperation
from model.method.OperationFactory import BaseOperationFactory


class TestBaseOperationFactory(unittest.TestCase):
    """
    The test cases for BaseOperationFactory.
    """
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_test_operation(self) -> BaseOperation:
        """Helper method to create a test operation with multiple steps."""
        steps = [
            BaseOperatingStep('Prepare solution', 
                              'Dissolve 1g salt in 100mL distilled water.'),
            BaseOperatingStep('Heat mixture', 
                              'Warm the solution to 37 degrees Celsius for '
                              '5 minutes.'),
            BaseOperatingStep('Cool down', 
                              'Let the solution cool to room temperature '
                              'before use.')
        ]
        return BaseOperation(steps)
    
    def _create_single_step_operation(self) -> BaseOperation:
        """Helper method to create an operation with a single step."""
        return BaseOperation([BaseOperatingStep('Mix reagents', 
                                                'Add 10uL of each reagent.')])
    
    def _create_empty_operation(self) -> BaseOperation:
        """Helper method to create an operation with no steps."""
        return BaseOperation([])
    
    # Tests for createFromFile()
    def test_create_from_file_empty_operation(self):
        """Test creating an operation from file with no steps."""
        filename = os.path.join(self.temp_dir, 'empty.md')
        
        original_op = self._create_empty_operation()
        BaseOperationFactory.dumpToDataFile(original_op, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertIsInstance(created_op, BaseOperation)
        self.assertEqual(len(created_op.steps), 0)
    
    def test_create_from_file_single_step(self):
        """Test creating an operation from file with one step."""
        filename = os.path.join(self.temp_dir, 'single.md')
        
        original_op = self._create_single_step_operation()
        BaseOperationFactory.dumpToDataFile(original_op, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(len(created_op.steps), 1)
        self.assertEqual(created_op.steps[0].name, 'Mix reagents')
        self.assertTrue('Add 10uL of each reagent' in 
                        created_op.steps[0].description)
    
    def test_create_from_file_multiple_steps(self):
        """Test creating an operation from file with multiple steps."""
        filename = os.path.join(self.temp_dir, 'multi.md')
        
        original_op = self._create_test_operation()
        BaseOperationFactory.dumpToDataFile(original_op, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(len(created_op.steps), 3)
        self.assertEqual(created_op.steps[0].name, 'Prepare solution')
        self.assertEqual(created_op.steps[1].name, 'Heat mixture')
        self.assertEqual(created_op.steps[2].name, 'Cool down')
    
    def test_create_from_file_round_trip(self):
        """Test that dump and create produce equivalent results."""
        filename = os.path.join(self.temp_dir, 'roundtrip.md')
        
        original_op = self._create_test_operation()
        BaseOperationFactory.dumpToDataFile(original_op, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(len(original_op.steps), len(created_op.steps))
        for (orig_step, created_step) in \
            zip(original_op.steps, created_op.steps):
            self.assertEqual(orig_step.name, created_step.name)
    
    def test_create_from_nonexistent_file_raises_exception(self):
        """Test creating from nonexistent file raises FileNotFoundError."""
        with self.assertRaises(FileNotFoundError):
            BaseOperationFactory.createFromFile('/nonexistent/path/file.md')
    
    def test_create_from_file_preserves_step_order(self):
        """Test that step order is preserved through dump and creation."""
        filename = os.path.join(self.temp_dir, 'order.md')
        
        steps = [
            BaseOperatingStep('First', 'Do first.'),
            BaseOperatingStep('Second', 'Do second.'),
            BaseOperatingStep('Third', 'Do third.')
        ]
        original_op = BaseOperation(steps)
        BaseOperationFactory.dumpToDataFile(original_op, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(created_op.steps[0].name, 'First')
        self.assertEqual(created_op.steps[1].name, 'Second')
        self.assertEqual(created_op.steps[2].name, 'Third')
    
    def test_create_from_file_with_multiline_description(self):
        """Test creating from file with multiline descriptions."""
        filename = os.path.join(self.temp_dir, 'multiline.md')
        
        steps = [BaseOperatingStep('Complex step', 
                                   'Line 1 of description.\n\n'
                                   'Line 2 continues.\n\nFinal line.')]
        original_op = BaseOperation(steps)
        BaseOperationFactory.dumpToDataFile(original_op, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(len(created_op.steps), 1)
    
    # Tests for dumpToDataFile()
    def test_dump_to_file_creates_file(self):
        """Test that dumping creates the file."""
        filename = os.path.join(self.temp_dir, 'dump.md')
        
        operation = self._create_single_step_operation()
        BaseOperationFactory.dumpToDataFile(operation, filename)
        
        self.assertTrue(os.path.exists(filename))
    
    def test_dump_to_file_correct_format(self):
        """Test that dumped file has correct markdown format."""
        filename = os.path.join(self.temp_dir, 'format.md')
        
        operation = self._create_single_step_operation()
        BaseOperationFactory.dumpToDataFile(operation, filename)
        
        with open(filename, 'r') as f:
            content = f.read()
        
        self.assertIn('## Steps', content)
        self.assertIn('1. Mix reagents', content)
        self.assertIn('Add 10uL of each reagent.', content)
    
    def test_dump_to_file_multiple_steps_format(self):
        """Test dumped file format with multiple steps."""
        filename = os.path.join(self.temp_dir, 'multi_format.md')
        
        operation = self._create_test_operation()
        BaseOperationFactory.dumpToDataFile(operation, filename)
        
        with open(filename, 'r') as f:
            content = f.read()
        
        self.assertIn('1. Prepare solution', content)
        self.assertIn('2. Heat mixture', content)
        self.assertIn('3. Cool down', content)
    
    def test_dump_to_file_overwrites_existing(self):
        """Test that dumping overwrites existing file."""
        filename = os.path.join(self.temp_dir, 'overwrite.md')
        
        operation1 = self._create_test_operation()
        BaseOperationFactory.dumpToDataFile(operation1, filename)
        
        operation2 = self._create_single_step_operation()
        BaseOperationFactory.dumpToDataFile(operation2, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(len(created_op.steps), 1)
        self.assertEqual(created_op.steps[0].name, 'Mix reagents')
    
    def test_dump_empty_operation(self):
        """Test dumping empty operation."""
        filename = os.path.join(self.temp_dir, 'dump_empty.md')
        
        operation = self._create_empty_operation()
        BaseOperationFactory.dumpToDataFile(operation, filename)
        
        with open(filename, 'r') as f:
            content = f.read()
        
        self.assertIn('## Steps', content)
    
    def test_dump_to_nested_directory(self):
        """Test dumping to a nested directory path."""
        nested_dir = os.path.join(self.temp_dir, 'subdir')
        os.makedirs(nested_dir)
        filename = os.path.join(nested_dir, 'nested.md')
        
        operation = self._create_single_step_operation()
        BaseOperationFactory.dumpToDataFile(operation, filename)
        
        created_op = BaseOperationFactory.createFromFile(filename)
        
        self.assertEqual(len(created_op.steps), 1)
        self.assertEqual(created_op.steps[0].name, 'Mix reagents')


if __name__ == '__main__':
    unittest.main()
