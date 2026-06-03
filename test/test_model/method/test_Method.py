#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 11:49:40 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.versioning.Datetime import Date
from model.method.Method import BaseMethod
from model.method.Operation import BaseOperation, BaseOperatingStep


class TestBaseMethod(unittest.TestCase):
    """
    The test cases for BaseMethod.
    """    
    def _create_simple_operation(self) -> BaseOperation:
        """Helper method to create a simple operation with one step."""
        step = BaseOperatingStep('Mix reagents', 
                                 'Add 10uL of each reagent to the tube.')
        return BaseOperation([step])
    
    def _create_complex_operation(self) -> BaseOperation:
        """Helper method to create an operation with multiple steps."""
        steps = [
            BaseOperatingStep('Prepare solution', 
                              'Dissolve 1g salt in 100mL water.'),
            BaseOperatingStep('Heat mixture', 
                              'Warm the solution to 37C for 5 minutes.'),
            BaseOperatingStep('Cool down', 
                              'Let the solution cool to room temperature.')
        ]
        return BaseOperation(steps)
    
    def _create_basic_method(self, ID: int = 1, name: str = 'Test_Method', 
                            date: str = '', author: str = '') -> BaseMethod:
        """Helper method to create a basic method for testing."""
        operation = self._create_simple_operation()
        return BaseMethod(ID, name, operation, date, author)
    
    # Tests for BaseMethod.__init__()
    def test_initialization_with_minimum_params(self):
        """Test creating a method with minimal required parameters."""
        operation = self._create_simple_operation()
        method = BaseMethod(1, 'Basic_Method', operation)
        
        self.assertEqual(method.ID, 1)
        self.assertEqual(method.name, 'Basic_Method')
        self.assertEqual(str(method.date), '1970-01-01')
        self.assertEqual(method.author, '')
        self.assertEqual(method.operation, operation)
        self.assertIsInstance(method.references, ReferenceList)
        self.assertEqual(len(method.references), 0)
    
    def test_initialization_with_all_params(self):
        """Test creating a method with all parameters."""
        operation = self._create_complex_operation()
        refs = ReferenceList(['ref1', 'ref2'])
        date = Date.fromString('2026-01-15')
        method = BaseMethod(2, 'Complete_Method', operation, 
                            date, 'Dr. Smith', refs)
        
        self.assertEqual(method.ID, 2)
        self.assertEqual(method.date, date)
        self.assertEqual(method.author, 'Dr. Smith')
        self.assertEqual(len(method.operation.steps), 3)
        self.assertEqual(method.references, refs)
    
    def test_initialization_default_references(self):
        """Test that references defaults to empty ReferenceList."""
        operation = self._create_simple_operation()
        method = BaseMethod(3, 'Test', operation)
        
        self.assertIsInstance(method.references, ReferenceList)
        self.assertEqual(len(method.references), 0)
    
    def test_initialization_none_references(self):
        """Test that None references are converted to empty ReferenceList."""
        operation = self._create_simple_operation()
        method = BaseMethod(4, 'Test', operation, '', '', None)
        
        self.assertIsInstance(method.references, ReferenceList)
        self.assertEqual(len(method.references), 0)
    
    # Tests for __eq__
    def test_equality_identical_methods(self):
        """Test equality with identical methods."""
        op1 = self._create_simple_operation()
        op2 = self._create_simple_operation()
        
        method1 = BaseMethod(1, 'Same', op1)
        method2 = BaseMethod(2, 'Same', op2)
        
        self.assertEqual(method1, method2)
    
    def test_equality_different_names(self):
        """Test equality with different names."""
        op1 = self._create_simple_operation()
        op2 = self._create_simple_operation()
        
        method1 = BaseMethod(1, 'Name1', op1)
        method2 = BaseMethod(1, 'Name2', op2)
        
        self.assertNotEqual(method1, method2)
    
    def test_equality_different_dates(self):
        """Test equality with different dates."""
        op1 = self._create_simple_operation()
        op2 = self._create_simple_operation()
        
        date1 = Date.fromString('2026-01-01')
        date2 = Date.fromString('2026-01-02')
        method1 = BaseMethod(1, 'Name', op1, date1)
        method2 = BaseMethod(1, 'Name', op2, date2)
        
        self.assertNotEqual(method1, method2)
    
    def test_equality_different_authors(self):
        """Test equality with different authors."""
        op1 = self._create_simple_operation()
        op2 = self._create_simple_operation()
        
        method1 = BaseMethod(1, 'Name', op1, '', 'Author1')
        method2 = BaseMethod(1, 'Name', op2, '', 'Author2')
        
        self.assertNotEqual(method1, method2)
    
    def test_equality_different_operations(self):
        """Test equality with different operations."""
        op1 = BaseOperation([BaseOperatingStep('step1', 'desc1')])
        op2 = BaseOperation([BaseOperatingStep('step2', 'desc2')])
        
        method1 = BaseMethod(1, 'Name', op1)
        method2 = BaseMethod(1, 'Name', op2)
        
        self.assertNotEqual(method1, method2)
    
    def test_equality_different_references(self):
        """Test equality with different references."""
        op = self._create_simple_operation()
        refs1 = ReferenceList(['ref1'])
        refs2 = ReferenceList(['ref2'])
        
        method1 = BaseMethod(1, 'Name', op, '', '', refs1)
        method2 = BaseMethod(1, 'Name', op, '', '', refs2)
        
        self.assertNotEqual(method1, method2)
    
    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        operation = self._create_simple_operation()
        method = BaseMethod(1, 'Test', operation)
        
        self.assertNotEqual(method, "not a method")
        self.assertNotEqual(method, 123)
        self.assertNotEqual(method, None)
    
    # Tests for method attributes access
    def test_id_access(self):
        """Test ID attribute is accessible."""
        method = self._create_basic_method(ID=999)
        self.assertEqual(method.ID, 999)
    
    def test_name_access(self):
        """Test name attribute is accessible."""
        method = self._create_basic_method(name='My_Cool_Method')
        self.assertEqual(method.name, 'My_Cool_Method')
    
    def test_operation_access(self):
        """Test operation attribute is accessible."""
        complex_op = self._create_complex_operation()
        method = BaseMethod(1, 'Test', complex_op)
        
        self.assertEqual(len(method.operation.steps), 3)
        self.assertEqual(method.operation.steps[0].name, 'Prepare solution')
    
    def test_references_access(self):
        """Test references attribute is accessible."""
        operation = self._create_simple_operation()
        refs = ReferenceList(['pub1', 'pub2', 'pub3'])
        method = BaseMethod(1, 'Test', operation, '', '', refs)
        
        self.assertEqual(len(method.references), 3)


if __name__ == '__main__':
    unittest.main()
