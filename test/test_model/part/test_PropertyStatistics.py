#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 18:49:15 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.PropertyStatistics import PropertyStatisticalFunction
from model.quantity.MeasureException import MeasureUnitInconsistentException
from model.quantity.MeasureStatistics import MeasureStatisticalFunction
from model.part.Property import BaseProperty
from model.part.PropertyException import \
    PropertyInsufficientForStatisticException
from model.quantity.Measure import BaseMeasure
from infrastructure.statistics.Function import Mean


class TestPropertyStatisticalFunction(unittest.TestCase):
    """
    The test cases for PropertyStatisticalFunction.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.measure1 = BaseMeasure('strength', 100, 'AU')
        self.measure2 = BaseMeasure('strength', 200, 'AU')
        self.measure3 = BaseMeasure('strength', 150, 'AU')
        
        self.prop1 = BaseProperty('strength', self.measure1)
        self.prop2 = BaseProperty('strength', self.measure2)
        self.prop3 = BaseProperty('strength', self.measure3)
        
        self.mean_statistic = MeasureStatisticalFunction(Mean())

    # Tests for __init__()
    def test_initialization_with_mean(self):
        """Test initialization with Mean statistic."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        self.assertEqual(func.statistic, self.mean_statistic)

    # Tests for __call__() - basic functionality
    def test_call_single_property(self):
        """Test calculating statistic on single property."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([self.prop1])

        self.assertIsInstance(result, BaseProperty)
        self.assertEqual(result.name, 'strength')
        self.assertEqual(result.value.value, 100.0)
        self.assertEqual(result.value.unit, self.measure1.unit)

    def test_call_multiple_properties(self):
        """Test calculating mean on multiple properties."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([self.prop1, self.prop2])

        expected_mean = (100 + 200) / 2
        self.assertEqual(result.value.value, expected_mean)
        self.assertEqual(result.name, 'strength')

    def test_call_three_properties(self):
        """Test calculating statistic on three properties."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([self.prop1, self.prop2, self.prop3])

        expected_mean = (100 + 200 + 150) / 3
        self.assertAlmostEqual(result.value.value, expected_mean)

    # Tests for __call__() - property preservation
    def test_call_preserves_property_name(self):
        """Test that result has same name as input properties."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([self.prop1, self.prop2])

        self.assertEqual(result.name, 'strength')

    def test_call_preserves_property_unit(self):
        """Test that result preserves original unit."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([self.prop1, self.prop2])

        self.assertEqual(result.value.unit.name, 'AU')

    def test_call_creates_new_object(self):
        """Test that result is a new property object."""
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([self.prop1])

        self.assertIsNot(result, self.prop1)
        self.assertIsNot(result.value, self.prop1.value)

    def test_call_preserves_calibration_id(self):
        """Test that calibrationID is preserved from cloned property."""
        prop_with_id = BaseProperty('strength', self.measure1, 
                                    calibrationID = 42)
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([prop_with_id])

        self.assertEqual(result.calibrationID, 42)

    # Tests for __call__() - error handling
    def test_call_empty_list_raises(self):
        """
        Test that empty list raises PropertyInsufficientForStatisticException.
        """
        func = PropertyStatisticalFunction(self.mean_statistic)

        with self.assertRaises(PropertyInsufficientForStatisticException):
            func([])

    def test_call_with_same_units_different_names(self):
        """
        Test handling properties with same units but we only test 
        mean calculation.
        """
        prop2 = BaseProperty('strength_copy', 
                             BaseMeasure('strength', 50, 'AU'))
        func = PropertyStatisticalFunction(self.mean_statistic)

        result = func([prop2])

        self.assertEqual(result.value.value, 50.0)

    # Edge cases
    def test_call_with_different_units_raises(self):
        """Test that properties with different units raise exception."""
        # Different units should cause MeasureStatisticalFunction to fail
        prop1 = BaseProperty('prop', BaseMeasure('prop', 100, 'AU'))
        prop2 = BaseProperty('prop', BaseMeasure('prop', 200, 'mM'))
        func = PropertyStatisticalFunction(self.mean_statistic)

        with self.assertRaises(MeasureUnitInconsistentException):
            func([prop1, prop2])


if __name__ == '__main__':
    unittest.main()
