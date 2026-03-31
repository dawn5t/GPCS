#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:52:26 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.statistics.Function import Mean, Median


class TestMean(unittest.TestCase):
    """
    The test cases for Mean.
    """
    def setUp(self) -> None:
        self.func = Mean()
    
    def test_call_integer_samples(self):
        """Test calculating mean with integer samples."""
        result = self.func([1, 2, 3, 4, 5])
        
        self.assertEqual(result, 3.0)
    
    def test_call_float_samples(self):
        """Test calculating mean with float samples."""
        result = self.func([1.5, 2.5, 3.5, 4.5])
        
        self.assertEqual(result, 3.0)
    
    def test_call_single_sample(self):
        """Test calculating mean with single sample."""
        result = self.func([42])
        
        self.assertEqual(result, 42.0)
    
    def test_call_negative_samples(self):
        """Test calculating mean with negative samples."""
        result = self.func([-5, -3, -1, 1, 3, 5])
        
        self.assertEqual(result, 0.0)
    
    def test_call_mixed_positive_negative(self):
        """Test calculating mean with mixed positive and negative values."""
        result = self.func([-10, 20])
        
        self.assertEqual(result, 5.0)
    
    def test_call_decimal_values(self):
        """Test calculating mean with decimal values."""
        result = self.func([1.1, 2.2, 3.3, 4.4])
        
        # Note: floating point precision
        self.assertAlmostEqual(result, 2.75)

class TestMedian(unittest.TestCase):
    """
    The test cases for Median.
    """
    def setUp(self) -> None:
        self.func = Median()
    
    def test_call_odd_number_of_elements(self):
        """Test calculating median with odd number of elements."""
        result = self.func([1, 2, 3, 4, 5])
        
        self.assertEqual(result, 3)
    
    def test_call_even_number_of_elements(self):
        """Test calculating median with even number of elements."""
        result = self.func([1, 2, 3, 4])
        
        self.assertEqual(result, 2.5)
    
    def test_call_single_element(self):
        """Test calculating median with single element."""
        result = self.func([42])
        
        self.assertEqual(result, 42)
    
    def test_call_two_elements(self):
        """Test calculating median with two elements."""
        result = self.func([10, 20])
        
        self.assertEqual(result, 15.0)
    
    def test_call_unsorted_list(self):
        """Test calculating median with unsorted list (should sort internally)."""
        result = self.func([5, 1, 3, 2, 4])
        
        self.assertEqual(result, 3)
    
    def test_call_negative_values(self):
        """Test calculating median with negative values."""
        result = self.func([-5, -2, -8, -1, -3])
        
        self.assertEqual(result, -3)
    
    def test_call_float_values(self):
        """Test calculating median with float values."""
        result = self.func([1.1, 2.2, 3.3])
        
        self.assertEqual(result, 2.2)
    
    def test_call_mixed_integers_and_floats(self):
        """Test calculating median with mixed integers and floats."""
        result = self.func([1, 2.5, 3])
        
        # Statistics module handles this correctly
        self.assertEqual(result, 2.5)


if __name__ == '__main__':
    unittest.main()
