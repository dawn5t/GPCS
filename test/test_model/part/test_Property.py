#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Apr 10 22:20:38 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.Property import BaseProperty, RelativeProperty
from model.quantity.Measure import BaseMeasure


class TestBaseProperty(unittest.TestCase):
    """
    The test cases for BaseProperty.
    """
    # Tests for __init__()
    def test_initialization_with_all_params(self):
        """Test creating a property with all parameters."""
        value = BaseMeasure('strength', 100, 'a.u.')
        prop = BaseProperty('promoter_strength', value, calibrationID=1)

        self.assertEqual(prop.name, 'promoter_strength')
        self.assertEqual(prop.value, value)
        self.assertEqual(prop.calibrationID, 1)

    def test_initialization_without_calibration_id(self):
        """Test creating a property without calibration ID."""
        value = BaseMeasure('strength', 100, 'a.u.')
        prop = BaseProperty('promoter_strength', value)

        self.assertEqual(prop.name, 'promoter_strength')
        self.assertEqual(prop.value, value)
        self.assertIsNone(prop.calibrationID)

    def test_initialization_with_different_value_types(self):
        """Test creating properties with different measure value types."""
        numeric_value = BaseMeasure('count', 50)
        string_value = BaseMeasure('type', 'Type A')
        float_value = BaseMeasure('concentration', 2.5, 'mM')

        prop1 = BaseProperty('numeric_prop', numeric_value)
        prop2 = BaseProperty('string_prop', string_value)
        prop3 = BaseProperty('float_prop', float_value)

        self.assertEqual(prop1.value.value, 50)
        self.assertEqual(prop2.value.value, 'Type A')
        self.assertEqual(prop3.value.value, 2.5)

    # Tests for clone()
    def test_clone_creates_new_object(self):
        """Test that clone creates a new object."""
        value = BaseMeasure('strength', 100)
        original = BaseProperty('test_prop', value, calibrationID=5)
        cloned = original.clone()

        self.assertIsNot(original, cloned)
        self.assertEqual(original.name, cloned.name)
        self.assertEqual(original.calibrationID, cloned.calibrationID)

    def test_clone_has_same_values(self):
        """Test that cloned object has the same values."""
        value = BaseMeasure('strength', 100, 'a.u.')
        original = BaseProperty('test_prop', value, calibrationID=1)
        cloned = original.clone()

        self.assertEqual(cloned.name, original.name)
        self.assertEqual(cloned.value.name, original.value.name)
        self.assertEqual(cloned.value.value, original.value.value)
        self.assertEqual(cloned.value.unit, original.value.unit)
        self.assertEqual(cloned.calibrationID, original.calibrationID)

    def test_clone_independent_value(self):
        """Test that cloned value is independent from original."""
        value = BaseMeasure('strength', 100)
        original = BaseProperty('test_prop', value, calibrationID=5)
        cloned = original.clone()

        self.assertIsNot(original.value, cloned.value)

    def test_clone_without_calibration_id(self):
        """Test cloning property without calibration ID."""
        value = BaseMeasure('strength', 100)
        original = BaseProperty('test_prop', value)
        cloned = original.clone()

        self.assertIsNone(cloned.calibrationID)

class TestRelativeProperty(unittest.TestCase):
    """
    The test cases for RelativeProperty.
    """
    # Tests for __init__()
    def test_relative_property_initialization(self):
        """Test creating a RelativeProperty with all parameters."""
        value = BaseMeasure('relative_strength', 1.5, 'fold')
        prop = RelativeProperty('rel_strength', value, referenceID=10, 
                               calibrationID=20)

        self.assertEqual(prop.name, 'rel_strength')
        self.assertEqual(prop.value, value)
        self.assertEqual(prop.referenceID, 10)
        self.assertEqual(prop.calibrationID, 20)

    def test_relative_property_without_calibration_id(self):
        """Test creating a RelativeProperty without calibration ID."""
        value = BaseMeasure('relative_strength', 1.5)
        prop = RelativeProperty('rel_strength', value, referenceID=10)

        self.assertEqual(prop.referenceID, 10)
        self.assertIsNone(prop.calibrationID)

    # Tests for clone()
    def test_relative_property_clone_creates_new_object(self):
        """Test that RelativeProperty clone creates new object."""
        value = BaseMeasure('relative_strength', 2.0)
        original = RelativeProperty('test_rel', value, referenceID=15, 
                                   calibrationID=30)
        cloned = original.clone()

        self.assertIsNot(original, cloned)
        self.assertEqual(cloned.name, original.name)
        self.assertEqual(cloned.referenceID, original.referenceID)
        self.assertEqual(cloned.calibrationID, original.calibrationID)

    def test_relative_property_clone_has_same_values(self):
        """Test that cloned RelativeProperty has same values."""
        value = BaseMeasure('relative_strength', 2.0, 'fold')
        original = RelativeProperty('test_rel', value, referenceID=15, 
                                   calibrationID=30)
        cloned = original.clone()

        self.assertEqual(cloned.name, original.name)
        self.assertEqual(cloned.value.value, original.value.value)
        self.assertEqual(cloned.referenceID, original.referenceID)
        self.assertEqual(cloned.calibrationID, original.calibrationID)

    def test_relative_property_clone_without_calibration_id(self):
        """Test cloning RelativeProperty without calibration ID."""
        value = BaseMeasure('relative_strength', 2.0)
        original = RelativeProperty('test_rel', value, referenceID=15)
        cloned = original.clone()

        self.assertEqual(cloned.referenceID, original.referenceID)
        self.assertIsNone(cloned.calibrationID)

    # Test inheritance relationship
    def test_relative_property_is_base_property(self):
        """Test that RelativeProperty is a subclass of BaseProperty."""
        value = BaseMeasure('strength', 100)
        prop = RelativeProperty('rel_prop', value, referenceID=5)

        self.assertIsInstance(prop, BaseProperty)
        self.assertEqual(prop.name, 'rel_prop')

    def test_relative_property_has_reference_id(self):
        """Test that RelativeProperty has referenceID attribute."""
        value = BaseMeasure('strength', 100)
        prop = RelativeProperty('test_prop', value, referenceID=99)

        self.assertTrue(hasattr(prop, 'referenceID'))
        self.assertEqual(prop.referenceID, 99)


if __name__ == '__main__':
    unittest.main()
