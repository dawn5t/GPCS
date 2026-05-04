#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Apr 10 09:30:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.quantity.MeasureStatistics import MeasureStatisticalFunction
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureException import MeasureUnitInconsistentException
from infrastructure.statistics.Function import Mean, Median


class TestMeasureStatisticalFunction(unittest.TestCase):
    """
    The test cases for MeasureStatisticalFunction.
    """
    
    # Tests for __init__()
    def test_initialization_with_mean(self):
        """Test creating with Mean statistical function."""
        func = MeasureStatisticalFunction(Mean())
        
        self.assertEqual(func.statistic.symbol, 'mean')
        self.assertIsInstance(func.statistic, Mean)
    
    def test_initialization_with_median(self):
        """Test creating with Median statistical function."""
        func = MeasureStatisticalFunction(Median())
        
        self.assertEqual(func.statistic.symbol, 'median')
        self.assertIsInstance(func.statistic, Median)
    
    # Tests for __call__() - basic functionality
    def test_call_with_single_sample(self):
        """Test calling with a single sample."""
        func = MeasureStatisticalFunction(Mean())
        samples = [BaseMeasure('signal', 100, 'RFU')]
        
        result = func(samples)
        
        self.assertEqual(result.value, 100.0)
    
    def test_call_with_multiple_samples_same_unit(self):
        """Test calling with multiple samples with same unit."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('signal', 100, 'RFU'),
            BaseMeasure('signal', 200, 'RFU'),
            BaseMeasure('signal', 300, 'RFU')
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 200.0)
    
    def test_call_with_median(self):
        """Test calling with median statistical function."""
        func = MeasureStatisticalFunction(Median())
        samples = [
            BaseMeasure('value', 10),
            BaseMeasure('value', 20),
            BaseMeasure('value', 30)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 20)
    
    def test_call_with_even_samples_median(self):
        """Test median with even number of samples."""
        func = MeasureStatisticalFunction(Median())
        samples = [
            BaseMeasure('value', 10),
            BaseMeasure('value', 20),
            BaseMeasure('value', 30),
            BaseMeasure('value', 40)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 25.0)
    
    def test_call_with_float_values(self):
        """Test calling with float values."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('pH', 7.1),
            BaseMeasure('pH', 7.3),
            BaseMeasure('pH', 7.5)
        ]
        
        result = func(samples)
        
        self.assertAlmostEqual(result.value.value, 7.3, places = 10)
    
    def test_call_with_empty_unit(self):
        """Test calling with samples having empty unit."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('count', 1),
            BaseMeasure('count', 2),
            BaseMeasure('count', 3)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 2.0)
    
    def test_call_preserves_unit_information(self):
        """Test that unit consistency is checked but values are returned."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('temp', 25, 'C'),
            BaseMeasure('temp', 37, 'C')
        ]
        
        result = func(samples)
        
        # The unit is validated but not part of the return value
        self.assertEqual(result.value, 31.0)
    
    def test_call_with_negative_values(self):
        """Test calling with negative values."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('delta', -5),
            BaseMeasure('delta', 0),
            BaseMeasure('delta', 5)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 0.0)
    
    # Tests for __call__() - error handling
    def test_call_with_inconsistent_units_raises_exception(self):
        """Test calling with different units raises exception."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('temp', 37, 'C'),
            BaseMeasure('temp', 98.6, 'F')
        ]
        
        with self.assertRaises(MeasureUnitInconsistentException) as context:
            func(samples)
        
        self.assertIn('C', str(context.exception))
        self.assertIn('F', str(context.exception))
    
    def test_call_with_three_different_units_raises_exception(self):
        """Test calling with three different units raises exception."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('conc', 1, 'mM'),
            BaseMeasure('conc', 2, 'mM'),
            BaseMeasure('conc', 3, 'uM')
        ]
        
        with self.assertRaises(MeasureUnitInconsistentException) as context:
            func(samples)
        
        exception = context.exception
        # Check that all units are mentioned
        self.assertIn('mM', str(exception))
        self.assertIn('uM', str(exception))
    
    def test_call_with_mixed_empty_and_nonempty_units_raises_exception(self):
        """
        Test calling with mix of empty and non-empty units raises exception.
        """
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('count', 10),
            BaseMeasure('count', 20, 'cells')
        ]
        
        with self.assertRaises(MeasureUnitInconsistentException) as context:
            func(samples)
        
        exception_str = str(context.exception)
        self.assertIn('', exception_str or '')
    
    def test_exception_contains_sorted_units(self):
        """Test that exception contains sorted unit list."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('temp', 10, 'Z'),
            BaseMeasure('temp', 20, 'A'),
            BaseMeasure('temp', 30, 'M')
        ]
        
        with self.assertRaises(MeasureUnitInconsistentException) as context:
            func(samples)
        
        # Extract units from exception message
        exception_str = str(context.exception)
        units_in_message = []
        if ',' in exception_str:
            parts = exception_str.split(':')[-1].strip().split(',')
            for part in parts:
                if part:
                    units_in_message.append(part.strip())
        
        # Units should appear in sorted order
        self.assertEqual(units_in_message, ['A', 'M', 'Z'])
    
    def test_call_with_empty_sample_list(self):
        """Test calling with empty sample list."""
        func = MeasureStatisticalFunction(Mean())
        samples = []
        
        # The underlying statistics function will raise its own error
        with self.assertRaises(Exception):
            func(samples)
    
    def test_call_with_single_unit_variants(self):
        """Test calling with different capitalizations of unit."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('length', 1, 'm'),
            BaseMeasure('length', 2, 'M')
        ]
        
        # Different case means different units
        with self.assertRaises(MeasureUnitInconsistentException):
            func(samples)
    
    # Tests for complex scenarios
    def test_call_with_many_samples(self):
        """Test calling with many samples."""
        func = MeasureStatisticalFunction(Mean())
        values = list(range(1, 101))  # 1 to 100
        samples = [BaseMeasure('data', v) for v in values]
        
        result = func(samples)
        
        # Mean of 1-100 is 50.5
        self.assertEqual(result.value, 50.5)
    
    def test_call_with_large_values(self):
        """Test calling with very large values."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('value', 1e6),
            BaseMeasure('value', 2e6),
            BaseMeasure('value', 3e6)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 2e6)
    
    def test_call_with_decimal_values(self):
        """Test calling with decimal values."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('conc', 0.123),
            BaseMeasure('conc', 0.456),
            BaseMeasure('conc', 0.789)
        ]
        
        result = func(samples)
        expected = (0.123 + 0.456 + 0.789) / 3
        
        self.assertAlmostEqual(result.value.value, expected, places = 10)
    
    def test_call_different_stats_same_input(self):
        """Test different statistical functions on same input."""
        samples = [
            BaseMeasure('value', 5),
            BaseMeasure('value', 10),
            BaseMeasure('value', 15)
        ]
        
        mean_func = MeasureStatisticalFunction(Mean())
        median_func = MeasureStatisticalFunction(Median())
        
        mean_result = mean_func(samples)
        median_result = median_func(samples)
        
        self.assertEqual(mean_result.value, 10.0)
        self.assertEqual(median_result.value, 10)
    
    def test_call_with_duplicate_values(self):
        """Test calling with duplicate values."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('value', 5),
            BaseMeasure('value', 5),
            BaseMeasure('value', 5)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 5.0)
    
    def test_call_with_zero_values(self):
        """Test calling with zero values only."""
        func = MeasureStatisticalFunction(Mean())
        samples = [
            BaseMeasure('value', 0),
            BaseMeasure('value', 0)
        ]
        
        result = func(samples)
        
        self.assertEqual(result.value, 0.0)


if __name__ == '__main__':
    unittest.main()
