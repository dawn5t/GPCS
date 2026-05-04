#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun May  3 18:40:07 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.quantity.MeasureValue import MeasureValue
from infrastructure.statistics.Distribution import DiscreteDistribution


class TestMeasureValue(unittest.TestCase):
    """
    The test cases for MeasureValue.
    """
    # Tests for __init__()
    def test_initialization_with_int_value(self):
        """Test creating a MeasureValue with integer."""
        mv = MeasureValue(1)

        self.assertEqual(mv.value, 1)
        self.assertIsNone(mv.distribution)

    def test_initialization_with_float_value(self):
        """Test creating a MeasureValue with float."""
        mv = MeasureValue(3.14)

        self.assertEqual(mv.value, 3.14)
        self.assertIsNone(mv.distribution)

    def test_initialization_with_string_value(self):
        """Test creating a MeasureValue with string."""
        mv = MeasureValue('sample')

        self.assertEqual(mv.value, 'sample')
        self.assertIsNone(mv.distribution)

    def test_initialization_with_none_value(self):
        """Test creating a MeasureValue with None."""
        mv = MeasureValue(None)

        self.assertIsNone(mv.value)
        self.assertIsNone(mv.distribution)

    def test_initialization_with_distribution(self):
        """Test creating a MeasureValue with distribution parameter."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(1, distribution=dist)

        self.assertEqual(mv.value, 1)
        self.assertIsNotNone(mv.distribution)
        self.assertEqual(mv.distribution.densityMap, {1: 1, 2: 1, 3: 1})

    def test_initialization_with_distribution_none(self):
        """Test creating a MeasureValue with explicit None distribution."""
        mv = MeasureValue(1, distribution=None)

        self.assertEqual(mv.value, 1)
        self.assertIsNone(mv.distribution)

    # Tests for __eq__()
    def test_equality_identical_values(self):
        """Test equality with identical values."""
        v1 = MeasureValue(1)
        v2 = MeasureValue(1)

        self.assertEqual(v1, v2)

    def test_equality_different_values(self):
        """Test equality with different values."""
        v1 = MeasureValue(1)
        v2 = MeasureValue(3)

        self.assertNotEqual(v1, v2)

    def test_equality_int_float_same_value(self):
        """Test equality with semantically equal but different type values."""
        v1 = MeasureValue(5)
        v2 = MeasureValue(5.0)

        self.assertEqual(v1, v2)

    def test_equality_with_primitive(self):
        """Test equality with primitive value."""
        mv = MeasureValue(1)

        self.assertEqual(mv, 1)

    def test_equality_different_types(self):
        """Test equality with different type returns False."""
        mv = MeasureValue('text')

        self.assertNotEqual(mv, 'text object')
        self.assertNotEqual(mv, {'value': 'text'})

    def test_equality_with_same_distribution(self):
        """Test equality with same value and distribution."""
        dist1 = DiscreteDistribution([1, 2, 3])
        dist2 = DiscreteDistribution([1, 2, 3])
        v1 = MeasureValue(10, distribution=dist1)
        v2 = MeasureValue(10, distribution=dist2)

        self.assertEqual(v1, v2)

    def test_equality_with_different_distribution(self):
        """Test inequality with same value but different distributions."""
        dist1 = DiscreteDistribution([1, 2, 3])
        dist2 = DiscreteDistribution([4, 5, 6])
        v1 = MeasureValue(999, distribution=dist1)
        v2 = MeasureValue(10, distribution=dist2)

        self.assertNotEqual(v1, v2)

    def test_equality_with_none_vs_distribution(self):
        """Test inequality when one has distribution and other doesn't."""
        dist = DiscreteDistribution([1, 2, 3])
        v1 = MeasureValue(999)
        v2 = MeasureValue(10, distribution=dist)

        self.assertNotEqual(v1, v2)

    # Tests for __hash__()
    def test_hash_consistent(self):
        """Test that hash is consistent."""
        mv = MeasureValue(1)

        hash1 = hash(mv)
        hash2 = hash(mv)

        self.assertEqual(hash1, hash2)

    def test_hash_equal_objects_same_hash(self):
        """Test that equal objects have the same hash."""
        v1 = MeasureValue(1)
        v2 = MeasureValue(1)

        self.assertEqual(hash(v1), hash(v2))

    def test_hash_different_values_different_hash(self):
        """Test that values with different content have different hashes."""
        v1 = MeasureValue(1)
        v2 = MeasureValue(3)

        self.assertNotEqual(hash(v1), hash(v2))

    def test_hash_with_distribution(self):
        """Test hash with distribution."""
        dist1 = DiscreteDistribution([1, 2, 3])
        dist2 = DiscreteDistribution([1, 2, 3])
        v1 = MeasureValue(10, distribution=dist1)
        v2 = MeasureValue(10, distribution=dist2)

        self.assertEqual(hash(v1), hash(v2))

    def test_hash_different_distribution_different_hash(self):
        """
        Test that values with different distributions have different hashes.
        """
        dist1 = DiscreteDistribution([1, 2, 3])
        dist2 = DiscreteDistribution([4, 5, 6])
        v1 = MeasureValue(10, distribution=dist1)
        v2 = MeasureValue(10, distribution=dist2)

        self.assertNotEqual(hash(v1), hash(v2))

    def test_measure_value_in_set(self):
        """Test that MeasureValues can be used in sets."""
        v1 = MeasureValue(1)
        v2 = MeasureValue(3)
        v3 = MeasureValue(1)  # Same as v1

        value_set = {v1, v2, v3}

        self.assertEqual(len(value_set), 2)
        self.assertIn(v1, value_set)

    def test_measure_value_as_dict_key(self):
        """Test that MeasureValues can be used as dictionary keys."""
        mv = MeasureValue(1)
        value_dict = {mv: 'answer'}

        self.assertEqual(value_dict[mv], 'answer')

    # Tests for comparison operators
    def test_gt_with_primitive(self):
        """Test greater than with primitive value."""
        mv = MeasureValue(50)

        self.assertTrue(mv > 40)
        self.assertFalse(mv > 60)

    def test_lt_with_primitive(self):
        """Test less than with primitive value."""
        mv = MeasureValue(50)

        self.assertTrue(mv < 60)
        self.assertFalse(mv < 40)

    def test_ge_with_primitive(self):
        """Test greater or equal with primitive value."""
        mv = MeasureValue(50)

        self.assertTrue(mv >= 50)
        self.assertTrue(mv >= 40)
        self.assertFalse(mv >= 60)

    def test_le_with_primitive(self):
        """Test less or equal with primitive value."""
        mv = MeasureValue(50)

        self.assertTrue(mv <= 50)
        self.assertTrue(mv <= 60)
        self.assertFalse(mv <= 40)

    def test_comparison_with_measure_value(self):
        """Test comparison with another MeasureValue."""
        v1 = MeasureValue(1)
        v2 = MeasureValue(0)

        self.assertTrue(v1 > v2)
        self.assertTrue(v2 < v1)

    # Tests for unary operators
    def test_abs_positive(self):
        """Test absolute value with positive number."""
        mv = MeasureValue(1)

        result = abs(mv)

        self.assertEqual(result.value, 1)

    def test_abs_negative(self):
        """Test absolute value with negative number."""
        mv = MeasureValue(-1)

        result = abs(mv)

        self.assertEqual(result.value, 1)

    def test_abs_with_distribution(self):
        """Test absolute value preserves distribution reference."""
        dist = DiscreteDistribution([-1, -2, -3])
        mv = MeasureValue(5, distribution=dist)

        result = abs(mv)

        self.assertIsNotNone(result.distribution)

    def test_negation(self):
        """Test negation operation."""
        mv = MeasureValue(1)

        result = -mv

        self.assertEqual(result.value, -1)

    def test_negation_with_distribution(self):
        """Test negation preserves distribution reference."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(5, distribution=dist)

        result = -mv

        self.assertIsNotNone(result.distribution)

    def test_invert(self):
        """Test bitwise NOT operation."""
        mv = MeasureValue(5)

        result = ~mv

        self.assertEqual(result.value, -6)

    # Tests for arithmetic operators
    def test_addition(self):
        """Test addition operation."""
        v1 = MeasureValue(10)
        v2 = MeasureValue(12)

        result = v1 + v2

        self.assertEqual(result.value, 22)

    def test_addition_with_distribution(self):
        """Test addition with distribution on one operand."""
        dist = DiscreteDistribution([1, 2, 3])
        v1 = MeasureValue(10, distribution=dist)
        v2 = MeasureValue(12)

        result = v1 + v2

        self.assertEqual(result.value, 22)
        self.assertIsNotNone(result.distribution)

    def test_addition_with_both_distributions(self):
        """Test addition with distributions on both operands."""
        dist1 = DiscreteDistribution([1, 2])
        dist2 = DiscreteDistribution([3, 4])
        v1 = MeasureValue(10, distribution=dist1)
        v2 = MeasureValue(12, distribution=dist2)

        result = v1 + v2

        self.assertEqual(result.value, 22)
        self.assertIsNotNone(result.distribution)

    def test_subtraction(self):
        """Test subtraction operation."""
        v1 = MeasureValue(10)
        v2 = MeasureValue(8)

        result = v1 - v2

        self.assertEqual(result.value, 2)

    def test_subtraction_with_distribution(self):
        """Test subtraction with distribution on one operand."""
        dist = DiscreteDistribution([1, 2, 3])
        v1 = MeasureValue(10, distribution=dist)
        v2 = MeasureValue(8)

        result = v1 - v2

        self.assertEqual(result.value, 2)
        self.assertIsNotNone(result.distribution)

    def test_multiplication_by_primitive(self):
        """Test multiplication by primitive value."""
        mv = MeasureValue(7)

        result = mv * 3

        self.assertEqual(result.value, 21)

    def test_multiplication_with_distribution(self):
        """Test multiplication by primitive preserves distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(7, distribution=dist)

        result = mv * 3

        self.assertEqual(result.value, 21)
        self.assertIsNotNone(result.distribution)

    def test_multiplication_of_two_measure_values(self):
        """Test multiplication of two MeasureValues."""
        v1 = MeasureValue(7)
        v2 = MeasureValue(3)

        result = v1 * v2

        self.assertEqual(result.value, 21)

    def test_multiplication_with_both_distributions(self):
        """Test multiplication with distributions on both operands."""
        dist1 = DiscreteDistribution([1, 2])
        dist2 = DiscreteDistribution([3, 4])
        v1 = MeasureValue(7, distribution=dist1)
        v2 = MeasureValue(3, distribution=dist2)

        result = v1 * v2

        self.assertEqual(result.value, 21)
        self.assertIsNotNone(result.distribution)

    def test_true_division_by_primitive(self):
        """Test true division by primitive value."""
        mv = MeasureValue(2)

        result = mv / 2

        self.assertEqual(result.value, 1.0)

    def test_true_division_with_distribution(self):
        """Test true division by primitive preserves distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(4, distribution=dist)

        result = mv / 2

        self.assertEqual(result.value, 2.0)
        self.assertIsNotNone(result.distribution)

    def test_floor_division_by_primitive(self):
        """Test floor division by primitive value."""
        mv = MeasureValue(3)

        result = mv // 2

        self.assertEqual(result.value, 1)

    def test_floor_division_with_distribution(self):
        """Test floor division by primitive preserves distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(6, distribution=dist)

        result = mv // 2

        self.assertEqual(result.value, 3)
        self.assertIsNotNone(result.distribution)

    def test_modulo(self):
        """Test modulo operation."""
        mv = MeasureValue(47)

        result = mv % 5

        self.assertEqual(result.value, 2)

    def test_modulo_with_distribution(self):
        """Test modulo preserves distribution reference."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(47, distribution=dist)

        result = mv % 5

        self.assertEqual(result.value, 2)
        self.assertIsNotNone(result.distribution)

    def test_power(self):
        """Test power operation."""
        mv = MeasureValue(3)

        result = mv ** 4

        self.assertEqual(result.value, 81)

    def test_power_with_distribution(self):
        """Test power preserves distribution reference."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(3, distribution=dist)

        result = mv ** 4

        self.assertEqual(result.value, 81)
        self.assertIsNotNone(result.distribution)

    # Tests for division between MeasureValues
    def test_true_division_by_measure_value(self):
        """Test true division by another MeasureValue."""
        v1 = MeasureValue(10)
        v2 = MeasureValue(2)

        result = v1 / v2

        self.assertEqual(result.value, 5.0)

    def test_true_division_with_one_distribution(self):
        """Test true division when one operand has distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        v1 = MeasureValue(10, distribution=dist)
        v2 = MeasureValue(2)

        result = v1 / v2

        self.assertEqual(result.value, 5.0)
        self.assertIsNotNone(result.distribution)

    def test_floordivision_by_measure_value(self):
        """Test floor division by another MeasureValue."""
        v1 = MeasureValue(10)
        v2 = MeasureValue(3)

        result = v1 // v2

        self.assertEqual(result.value, 3)

    # Tests for bitwise operators
    def test_bitwise_and(self):
        """Test bitwise AND operation."""
        v1 = MeasureValue(0b1100)
        v2 = MeasureValue(0b1010)

        result = v1 & v2

        self.assertEqual(result.value, 0b1000)

    def test_bitwise_xor(self):
        """Test bitwise XOR operation."""
        v1 = MeasureValue(0b1100)
        v2 = MeasureValue(0b1010)

        result = v1 ^ v2

        self.assertEqual(result.value, 0b0110)

    def test_bitwise_or(self):
        """Test bitwise OR operation."""
        v1 = MeasureValue(0b1100)
        v2 = MeasureValue(0b1010)

        result = v1 | v2

        self.assertEqual(result.value, 0b1110)

    # Tests for __str__()
    def test_str_int(self):
        """Test string representation with integer."""
        mv = MeasureValue(1)

        self.assertEqual(str(mv), '1')

    def test_str_float(self):
        """Test string representation with float."""
        mv = MeasureValue(3.14)

        self.assertEqual(str(mv), '3.14')

    def test_str_string(self):
        """Test string representation with string."""
        mv = MeasureValue('test')

        self.assertEqual(str(mv), 'test')

    # Tests for clone()
    def test_clone_creates_new_object(self):
        """Test that clone creates a new object."""
        original = MeasureValue(1)
        cloned = original.clone()

        self.assertIsNot(original, cloned)

    def test_clone_has_same_values(self):
        """Test that cloned object has the same values."""
        original = MeasureValue(3.14)
        cloned = original.clone()

        self.assertEqual(original.value, cloned.value)
        self.assertEqual(original.distribution, cloned.distribution)

    def test_clone_equals_original(self):
        """Test that cloned object equals original."""
        original = MeasureValue('text')
        cloned = original.clone()

        self.assertEqual(original, cloned)

    def test_clone_with_none_value(self):
        """Test that clone works with None value."""
        original = MeasureValue(None)
        cloned = original.clone()

        self.assertEqual(original, cloned)
        self.assertIsNone(cloned.value)

    def test_clone_with_distribution(self):
        """Test that clone preserves distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        original = MeasureValue(10, distribution=dist)
        cloned = original.clone()

        self.assertEqual(original, cloned)
        self.assertIsNotNone(cloned.distribution)
        self.assertEqual(original.distribution.densityMap, 
                         cloned.distribution.densityMap)

    def test_clone_distribution_independence(self):
        """Test that cloned distribution is independent from original."""
        dist = DiscreteDistribution([1, 2, 3])
        original = MeasureValue(10, distribution=dist)
        cloned = original.clone()

        self.assertIsNot(original.distribution, cloned.distribution)

    # Tests for fromDict()
    def test_from_dict_with_value_only(self):
        """Test deserialization with value only."""
        data = {'value': 1, 'dist': None}

        mv = MeasureValue.fromDict(data)

        self.assertEqual(mv.value, 1)
        self.assertIsNone(mv.distribution)

    def test_from_dict_with_float(self):
        """Test deserialization with float value."""
        data = {'value': 3.14, 'dist': None}

        mv = MeasureValue.fromDict(data)

        self.assertEqual(mv.value, 3.14)

    def test_from_dict_with_string(self):
        """Test deserialization with string value."""
        data = {'value': 'text', 'dist': None}

        mv = MeasureValue.fromDict(data)

        self.assertEqual(mv.value, 'text')

    def test_from_dict_with_none_value(self):
        """Test deserialization with None value."""
        data = {'value': None, 'dist': None}

        mv = MeasureValue.fromDict(data)

        self.assertIsNone(mv.value)

    def test_from_dict_with_distribution(self):
        """Test deserialization with distribution."""
        dist_data = {'values': [1, 2, 3], 'densityMap': {1: 1, 2: 1, 3: 1}}
        data = {'value': 10, 'dist': dist_data}

        mv = MeasureValue.fromDict(data)

        self.assertEqual(mv.value, 10)
        self.assertIsNotNone(mv.distribution)
        self.assertEqual(mv.distribution.densityMap, {1: 1, 2: 1, 3: 1})

    # Tests for toDict()
    def test_to_dict_with_int(self):
        """Test serialization with integer value."""
        mv = MeasureValue(1)

        data = mv.toDict()

        self.assertEqual(data['value'], 1)
        self.assertIsNone(data['dist'])

    def test_to_dict_with_float(self):
        """Test serialization with float value."""
        mv = MeasureValue(3.14)

        data = mv.toDict()

        self.assertEqual(data['value'], 3.14)
        self.assertIsNone(data['dist'])

    def test_to_dict_with_string(self):
        """Test serialization with string value."""
        mv = MeasureValue('text')

        data = mv.toDict()

        self.assertEqual(data['value'], 'text')
        self.assertIsNone(data['dist'])

    def test_to_dict_with_none(self):
        """Test serialization with None value."""
        mv = MeasureValue(None)

        data = mv.toDict()

        self.assertIsNone(data['value'])
        self.assertIsNone(data['dist'])

    def test_to_dict_with_distribution(self):
        """Test serialization with distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(10, distribution=dist)

        data = mv.toDict()

        self.assertEqual(data['value'], 10)
        self.assertIsNotNone(data['dist'])
        self.assertIn('values', data['dist'])

    def test_round_trip_with_distribution(self):
        """Test round-trip serialization with distribution."""
        dist = DiscreteDistribution([1, 2, 3])
        original = MeasureValue(10, distribution=dist)

        data = original.toDict()
        restored = MeasureValue.fromDict(data)

        self.assertEqual(original.value, restored.value)
        self.assertIsNotNone(restored.distribution)
        self.assertEqual(original.distribution.densityMap, restored.distribution.densityMap)

    def test_to_and_from_dict_round_trip(self):
        """Test that toDict and fromDict are inverses."""
        original = MeasureValue(1)

        data = original.toDict()
        restored = MeasureValue.fromDict(data)

        self.assertEqual(original, restored)

    def test_round_trip_with_float(self):
        """Test round-trip with float value."""
        original = MeasureValue(3.14159)

        data = original.toDict()
        restored = MeasureValue.fromDict(data)

        self.assertEqual(original.value, restored.value)

    def test_round_trip_with_string(self):
        """Test round-trip with string value."""
        original = MeasureValue('sample_text')

        data = original.toDict()
        restored = MeasureValue.fromDict(data)

        self.assertEqual(original, restored)

    # Tests for isSingleValue()
    def test_is_single_value_true(self):
        """Test isSingleValue returns True when distribution is None."""
        mv = MeasureValue(1)

        self.assertTrue(mv.isSingleValue())

    def test_is_single_value_with_none(self):
        """Test isSingleValue with None value."""
        mv = MeasureValue(None)

        self.assertTrue(mv.isSingleValue())

    def test_is_single_value_false_with_distribution(self):
        """Test isSingleValue returns False when distribution is present."""
        dist = DiscreteDistribution([1, 2, 3])
        mv = MeasureValue(10, distribution=dist)

        self.assertFalse(mv.isSingleValue())


if __name__ == '__main__':
    unittest.main()
