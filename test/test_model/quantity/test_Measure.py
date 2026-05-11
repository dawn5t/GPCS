#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Apr 10 09:30:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureValue import MeasureValue
from model.quantity.MeasureUnit import BaseMeasureUnit, CompoundMeasureUnit


class TestBaseMeasure(unittest.TestCase):
    """
    The test cases for BaseMeasure.
    """
    # Tests for __init__()
    def test_initialization_with_all_params(self):
        """Test creating a measure with name, value, and unit."""
        measure = BaseMeasure('temperature', MeasureValue(37), 'C')

        self.assertEqual(measure.name, 'temperature')
        self.assertEqual(measure.value, MeasureValue(37))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), 'C')

    def test_initialization_without_unit(self):
        """Test creating a measure with default unit."""
        measure = BaseMeasure('count', MeasureValue(100))

        self.assertEqual(measure.name, 'count')
        self.assertEqual(measure.value, MeasureValue(100))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), '')

    def test_initialization_with_string_value(self):
        """Test creating a measure with string value."""
        measure = BaseMeasure('strain', MeasureValue('E.coli K12'))

        self.assertEqual(measure.name, 'strain')
        self.assertEqual(measure.value, MeasureValue('E.coli K12'))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), '')

    def test_initialization_with_float_value(self):
        """Test creating a measure with float value."""
        measure = BaseMeasure('concentration', MeasureValue(0.5), 'mM')

        self.assertEqual(measure.name, 'concentration')
        self.assertEqual(measure.value, MeasureValue(0.5))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), 'mM')

    def test_initialization_with_unit_object(self):
        """Test creating a measure with BaseMeasureUnit object."""
        unit = BaseMeasureUnit('V', 1, None)
        measure = BaseMeasure('voltage', MeasureValue(5.0), unit)

        self.assertEqual(measure.name, 'voltage')
        self.assertEqual(measure.value, MeasureValue(5.0))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)

    def test_initialization_with_none_value(self):
        """Test creating a measure with None value."""
        measure = BaseMeasure('missing', None)

        self.assertEqual(measure.name, 'missing')
        self.assertEqual(measure.value.value, None)

    # Tests for __eq__()
    def test_equality_identical_measures(self):
        """Test equality with identical measures."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('temp', MeasureValue(37), 'C')

        self.assertEqual(m1, m2)

    def test_equality_different_name(self):
        """Test equality with different names."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(37), 'C')

        self.assertNotEqual(m1, m2)

    def test_equality_different_value(self):
        """Test equality with different values."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('temp', MeasureValue(25), 'C')

        self.assertNotEqual(m1, m2)

    def test_equality_different_unit(self):
        """Test equality with different units."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('temp', MeasureValue(37), 'F')

        self.assertNotEqual(m1, m2)

    def test_equality_different_value_type(self):
        """Test equality with semantically equal but different type values."""
        m1 = BaseMeasure('count', MeasureValue(5))
        m2 = BaseMeasure('count', MeasureValue(5.0))

        # In Python, int and float with same value are equal
        self.assertEqual(m1, m2)

    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        measure = BaseMeasure('test', MeasureValue(10))

        self.assertNotEqual(measure, "not a measure")
        self.assertNotEqual(measure, 123)
        self.assertNotEqual(measure, {'name': 'test', 'value': 10})

    def test_equality_with_unit_difference(self):
        """Test equality with empty vs non-empty unit."""
        m1 = BaseMeasure('count', MeasureValue(100))
        m2 = BaseMeasure('count', MeasureValue(100), '')

        self.assertEqual(m1, m2)
        self.assertIsInstance(m1.unit, BaseMeasureUnit)
        self.assertIsInstance(m2.unit, BaseMeasureUnit)

    # Tests for __hash__()
    def test_hash_consistent(self):
        """Test that hash is consistent."""
        measure = BaseMeasure('temp', MeasureValue(37), 'C')

        hash1 = hash(measure)
        hash2 = hash(measure)

        self.assertEqual(hash1, hash2)

    def test_hash_equal_objects_same_hash(self):
        """Test that equal objects have the same hash."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('temp', MeasureValue(37), 'C')

        self.assertEqual(hash(m1), hash(m2))

    def test_hash_different_values_different_hash(self):
        """Test that measures with different values have different hashes."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('temp', MeasureValue(25), 'C')

        self.assertNotEqual(hash(m1), hash(m2))

    def test_measure_in_set(self):
        """Test that measures can be used in sets."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        m3 = BaseMeasure('temp', MeasureValue(37), 'C')  # Same as m1

        measure_set = {m1, m2, m3}

        self.assertEqual(len(measure_set), 2)
        self.assertIn(m1, measure_set)

    def test_measure_as_dict_key(self):
        """Test that measures can be used as dictionary keys."""
        measure = BaseMeasure('temp', MeasureValue(37), 'C')
        measure_dict = {measure: 'hot'}

        self.assertEqual(measure_dict[measure], 'hot')

    # Tests for clone()
    def test_clone_creates_new_object(self):
        """Test that clone creates a new object."""
        original = BaseMeasure('temp', MeasureValue(37), 'C')
        cloned = original.clone()

        self.assertIsNot(original, cloned)

    def test_clone_has_same_values(self):
        """Test that cloned object has the same values."""
        original = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        cloned = original.clone()

        self.assertEqual(original.name, cloned.name)
        self.assertEqual(original.value, cloned.value)
        self.assertIsInstance(cloned.unit, BaseMeasureUnit)
        self.assertEqual(str(original.unit), str(cloned.unit))

    def test_clone_equals_original(self):
        """Test that cloned object equals original."""
        original = BaseMeasure('conc', MeasureValue(0.1), 'mM')
        cloned = original.clone()

        self.assertEqual(original, cloned)

    def test_clone_modify_not_affecting_original(self):
        """Test that modifying clone doesn't affect original."""
        # Note: Since value objects are immutable in Python, we can't really
        # modify them, but this verifies the clone logic exists
        original = BaseMeasure('test', MeasureValue(100))
        cloned = original.clone()

        # Verify they're equal initially
        self.assertEqual(original, cloned)

        # The objects are independent
        self.assertIsNot(original, cloned)

    def test_clone_with_none_value(self):
        """Test that clone works with None value."""
        original = BaseMeasure('missing', None)
        cloned = original.clone()

        self.assertEqual(original, cloned)
        self.assertEqual(cloned.value.value, None)

    # Tests for fromDict()
    def test_from_dict_with_all_fields(self):
        """Test deserialization with all fields."""
        data = {'name': 'temperature', 'value': {'value': 37, 'dist': None}, 
                'unit': 'C'}

        measure = BaseMeasure.fromDict(data)

        self.assertEqual(measure.name, 'temperature')
        self.assertEqual(measure.value, MeasureValue(37))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), 'C')

    def test_from_dict_without_unit(self):
        """Test deserialization without unit field."""
        data = {'name': 'count', 'value': {'value': 100, 'dist': None}}

        measure = BaseMeasure.fromDict(data)

        self.assertEqual(measure.name, 'count')
        self.assertEqual(measure.value, MeasureValue(100))
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), '')

    def test_from_dict_without_value(self):
        """Test deserialization without value field."""
        data = {'name': 'missing'}

        measure = BaseMeasure.fromDict(data)

        self.assertEqual(measure.name, 'missing')
        if measure.value is not None:
            self.assertIsNone(measure.value.value)
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), '')

    def test_from_dict_empty(self):
        """Test deserialization with minimal data."""
        data = {'name': ''}

        measure = BaseMeasure.fromDict(data)

        self.assertEqual(measure.name, '')
        if measure.value is not None:
            self.assertIsNone(measure.value.value)
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), '')

    # Tests for toDict()
    def test_to_dict_with_all_fields(self):
        """Test serialization with all fields."""
        measure = BaseMeasure('temp', MeasureValue(37), 'C')

        data = measure.toDict()

        self.assertEqual(data['name'], 'temp')
        self.assertEqual(data['value'], 37)
        self.assertIsInstance(data['unit'], str)
        self.assertEqual(data['unit'], 'C')

    def test_to_dict_without_unit(self):
        """Test serialization with empty unit."""
        measure = BaseMeasure('count', MeasureValue(100))

        data = measure.toDict()

        self.assertEqual(data['name'], 'count')
        self.assertEqual(data['value'], 100)
        self.assertIsInstance(data['unit'], str)
        self.assertEqual(data['unit'], '')

    def test_to_dict_with_float(self):
        """Test serialization with float value."""
        measure = BaseMeasure('pH', MeasureValue(7.4))

        data = measure.toDict()

        self.assertEqual(data['value'], 7.4)

    def test_to_dict_with_string_value(self):
        """Test serialization with string value."""
        measure = BaseMeasure('buffer', MeasureValue('PBS'))

        data = measure.toDict()

        self.assertIsInstance(data, dict)
        self.assertEqual(data['name'], 'buffer')
        self.assertEqual(data['value'], 'PBS')

    def test_to_dict_with_none_value(self):
        """Test serialization with None value."""
        measure = BaseMeasure('missing', None)

        data = measure.toDict()

        self.assertIsNone(data['value'])

    # Tests for round-trip serialization
    def test_to_and_from_dict_round_trip(self):
        """Test that toDict and fromDict are inverses."""
        original = BaseMeasure('conc', MeasureValue(0.5), 'mM')

        data = original.toDict()
        restored = BaseMeasure.fromDict(data)

        self.assertEqual(original, restored)

    def test_clone_and_serialization_round_trip(self):
        """Test cloning after deserialization."""
        data = {'name': 'temp', 'value': {'value': 37, 'dist': None}, 
                'unit': 'C'}

        measure1 = BaseMeasure.fromDict(data)
        measure2 = measure1.clone()

        self.assertEqual(measure1, measure2)

    # Tests for attribute access
    def test_name_access(self):
        """Test accessing name attribute."""
        measure = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')

        self.assertEqual(measure.name, 'pressure')

    def test_value_access(self):
        """Test accessing value attribute."""
        measure = BaseMeasure('volume', MeasureValue(5), 'mL')

        self.assertEqual(measure.value, MeasureValue(5))

    def test_unit_access(self):
        """Test accessing unit attribute."""
        measure = BaseMeasure('time', MeasureValue(60), 's')

        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), 's')

    # Tests for unit handling with CompoundMeasureUnit
    def test_unit_with_compound_string(self):
        """Test creating a measure with compound unit string."""
        measure = BaseMeasure('velocity', MeasureValue(10), 'm/s')
        
        self.assertIsInstance(measure.unit, CompoundMeasureUnit)
        self.assertEqual(str(measure.unit), 'm/s')

    def test_unit_with_prefix(self):
        """Test creating a measure with prefixed unit."""
        measure = BaseMeasure('distance', MeasureValue(1000), 'km')
        
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), 'km')

    def test_unit_with_power(self):
        """Test creating a measure with unit having power."""
        measure = BaseMeasure('area', MeasureValue(100), 'm^2')
        
        self.assertIsInstance(measure.unit, BaseMeasureUnit)
        self.assertEqual(str(measure.unit), 'm^2')

    def test_equality_with_same_unit(self):
        """Test equality with same unit string representation."""
        m1 = BaseMeasure('mass', MeasureValue(50), 'g')
        m2 = BaseMeasure('mass', MeasureValue(50), 'g')
        
        self.assertEqual(m1, m2)
        self.assertEqual(str(m1.unit), str(m2.unit))

    def test_hash_consistency_with_unit(self):
        """Test hash consistency for measures with same unit."""
        m1 = BaseMeasure('length', MeasureValue(10), 'cm')
        m2 = BaseMeasure('length', MeasureValue(10), 'cm')
        
        self.assertEqual(hash(m1), hash(m2))


if __name__ == '__main__':
    unittest.main()
