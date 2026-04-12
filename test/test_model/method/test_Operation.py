#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 11:59:06 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.method.Operation import BaseOperatingStep, BaseOperation


class TestBaseOperatingStep(unittest.TestCase):
    """
    The test cases for BaseOperatingStep.
    """
    # Tests for BaseOperatingStep.__init__()
    def test_initialization_with_params(self):
        """Test creating a step with name and description."""
        step = BaseOperatingStep('Heat sample', 'Warm to 37C for 10 minutes.')
        
        self.assertEqual(step.name, 'Heat sample')
        self.assertEqual(step.description, 'Warm to 37C for 10 minutes.')
    
    def test_initialization_empty_strings(self):
        """Test creating a step with empty strings."""
        step = BaseOperatingStep('', '')
        
        self.assertEqual(step.name, '')
        self.assertEqual(step.description, '')
    
    def test_initialization_long_description(self):
        """Test creating a step with long description."""
        long_desc = 'Add 10uL buffer, then incubate at room temperature ' \
                    'for 30 minutes. Centrifuge briefly to remove droplets '\
                    'from lid before measuring.'
        step = BaseOperatingStep('Incubation', long_desc)
        
        self.assertEqual(step.name, 'Incubation')
        self.assertEqual(step.description, long_desc)
    
    # Tests for __eq__
    def test_equality_identical_steps(self):
        """Test equality with identical steps."""
        step1 = BaseOperatingStep('Mix', 'Add 10uL of reagent.')
        step2 = BaseOperatingStep('Mix', 'Add 10uL of reagent.')
        
        self.assertEqual(step1, step2)
    
    def test_equality_different_names(self):
        """Test equality with different names."""
        step1 = BaseOperatingStep('Step1', 'Description.')
        step2 = BaseOperatingStep('Step2', 'Description.')
        
        self.assertNotEqual(step1, step2)
    
    def test_equality_different_descriptions(self):
        """Test equality with different descriptions."""
        step1 = BaseOperatingStep('Mix', 'Add 5uL reagent A.')
        step2 = BaseOperatingStep('Mix', 'Add 10uL reagent B.')
        
        self.assertNotEqual(step1, step2)
    
    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        step = BaseOperatingStep('Test', 'Description')
        
        self.assertNotEqual(step, "not a step")
        self.assertNotEqual(step, 123)
        self.assertNotEqual(step, None)


class TestBaseOperation(unittest.TestCase):
    """
    The test cases for BaseOperation.
    """
    
    # Tests for BaseOperation.__init__()
    def test_initialization_empty_steps(self):
        """Test creating an operation with no steps."""
        operation = BaseOperation([])
        
        self.assertEqual(len(operation.steps), 0)
        self.assertEqual(operation.steps, [])
    
    def test_initialization_single_step(self):
        """Test creating an operation with one step."""
        step = BaseOperatingStep('Mix', 'Add reagents together.')
        operation = BaseOperation([step])
        
        self.assertEqual(len(operation.steps), 1)
        self.assertEqual(operation.steps[0].name, 'Mix')
    
    def test_initialization_multiple_steps(self):
        """Test creating an operation with multiple steps."""
        steps = [
            BaseOperatingStep('Prepare', 'Set up equipment.'),
            BaseOperatingStep('Execute', 'Perform the experiment.'),
            BaseOperatingStep('Record', 'Document the results.')
        ]
        operation = BaseOperation(steps)
        
        self.assertEqual(len(operation.steps), 3)
        self.assertEqual(operation.steps[0].name, 'Prepare')
        self.assertEqual(operation.steps[1].name, 'Execute')
        self.assertEqual(operation.steps[2].name, 'Record')
    
    def test_initialization_preserves_step_order(self):
        """Test that step order is preserved."""
        steps = [
            BaseOperatingStep('Step 1', 'First'),
            BaseOperatingStep('Step 2', 'Second'),
            BaseOperatingStep('Step 3', 'Third')
        ]
        operation = BaseOperation(steps)
        
        self.assertEqual(operation.steps[0].name, 'Step 1')
        self.assertEqual(operation.steps[1].name, 'Step 2')
        self.assertEqual(operation.steps[2].name, 'Step 3')
    
    # Tests for __eq__
    def test_equality_identical_operations(self):
        """Test equality with identical operations."""
        step = BaseOperatingStep('Mix', 'Add reagents.')
        op1 = BaseOperation([step])
        op2 = BaseOperation([BaseOperatingStep('Mix', 'Add reagents.')])
        
        self.assertEqual(op1, op2)
    
    def test_equality_different_step_count(self):
        """Test equality with different number of steps."""
        step1 = BaseOperatingStep('First', 'Do first step.')
        step2 = BaseOperatingStep('Second', 'Do second step.')
        
        op1 = BaseOperation([step1])
        op2 = BaseOperation([step1, step2])
        
        self.assertNotEqual(op1, op2)
    
    def test_equality_different_step_content(self):
        """Test equality with different step content."""
        op1 = BaseOperation([BaseOperatingStep('Step', 'Desc A')])
        op2 = BaseOperation([BaseOperatingStep('Step', 'Desc B')])
        
        self.assertNotEqual(op1, op2)
    
    def test_equality_different_step_order(self):
        """Test equality with different step order."""
        op1 = BaseOperation([
            BaseOperatingStep('First', 'Do first.'),
            BaseOperatingStep('Second', 'Do second.')
        ])
        op2 = BaseOperation([
            BaseOperatingStep('Second', 'Do second.'),
            BaseOperatingStep('First', 'Do first.')
        ])
        
        self.assertNotEqual(op1, op2)
    
    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        operation = BaseOperation([BaseOperatingStep('Test', 'Desc')])
        
        self.assertNotEqual(operation, "not an operation")
        self.assertNotEqual(operation, 123)
        self.assertNotEqual(operation, None)
    
    def test_equality_both_empty(self):
        """Test equality of two empty operations."""
        op1 = BaseOperation([])
        op2 = BaseOperation([])
        
        self.assertEqual(op1, op2)
    
    # Tests for steps attribute access
    def test_steps_attribute_is_list(self):
        """Test that steps attribute is a list."""
        step = BaseOperatingStep('Test', 'Desc')
        operation = BaseOperation([step])
        
        self.assertIsInstance(operation.steps, list)
    
    def test_steps_modification_affects_operation(self):
        """Test that modifying the steps list affects the operation."""
        step1 = BaseOperatingStep('First', 'Do first.')
        operation = BaseOperation([step1])
        
        operation.steps.append(BaseOperatingStep('Second', 'Do second.'))
        
        self.assertEqual(len(operation.steps), 2)
    
    def test_empty_operation_access(self):
        """Test accessing steps of empty operation."""
        operation = BaseOperation([])
        
        with self.assertRaises(IndexError):
            _ = operation.steps[0]


if __name__ == '__main__':
    unittest.main()
