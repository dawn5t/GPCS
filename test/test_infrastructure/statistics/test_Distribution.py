#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Apr 14 08:48:42 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.statistics.Distribution import DiscreteDistribution


class TestDiscreteDistribution(unittest.TestCase):
    """
    The test cases for DiscreteDistribution.
    """
    # Tests for __init__()
    def test_initialization_with_none(self):
        """Test creating a distribution with None."""
        dist = DiscreteDistribution()

        self.assertEqual(dist.densityMap, {})

    def test_initialization_with_empty_list(self):
        """Test creating a distribution with empty list."""
        dist = DiscreteDistribution([])

        self.assertEqual(dist.densityMap, {})

    def test_initialization_with_values(self):
        """Test creating a distribution with values."""
        dist = DiscreteDistribution([1, 2, 3])

        self.assertEqual(dist.densityMap, {1: 1, 2: 1, 3: 1})

    def test_initialization_with_duplicates(self):
        """Test creating a distribution with duplicate values."""
        dist = DiscreteDistribution([1, 1, 2, 2, 2, 3])

        self.assertEqual(dist.densityMap, {1: 2, 2: 3, 3: 1})

    def test_initialization_with_floats(self):
        """Test creating a distribution with float values."""
        dist = DiscreteDistribution([1.5, 2.5, 1.5])

        self.assertEqual(dist.densityMap, {1.5: 2, 2.5: 1})

    # Tests for __call__()
    def test_call_existing_value(self):
        """Test getting density for existing value."""
        dist = DiscreteDistribution([1, 1, 2, 3])

        self.assertEqual(dist(1), 2)
        self.assertEqual(dist(2), 1)
        self.assertEqual(dist(3), 1)

    def test_call_non_existing_value(self):
        """Test getting density for non-existing value."""
        dist = DiscreteDistribution([1, 2, 3])

        self.assertEqual(dist(4), 0)

    def test_call_on_empty_distribution(self):
        """Test getting density on empty distribution."""
        dist = DiscreteDistribution()

        self.assertEqual(dist(1), 0)

    # Tests for __eq__()
    def test_equality_identical_distributions(self):
        """Test equality with identical distributions."""
        d1 = DiscreteDistribution([1, 2, 3])
        d2 = DiscreteDistribution([1, 2, 3])

        self.assertEqual(d1, d2)

    def test_equality_different_values(self):
        """Test equality with different values."""
        d1 = DiscreteDistribution([1, 2, 3])
        d2 = DiscreteDistribution([1, 2, 4])

        self.assertNotEqual(d1, d2)

    def test_equality_different_densities(self):
        """Test equality with different densities."""
        d1 = DiscreteDistribution([1, 1, 2])
        d2 = DiscreteDistribution([1, 2])

        self.assertNotEqual(d1, d2)

    def test_equality_empty_distributions(self):
        """Test equality with empty distributions."""
        d1 = DiscreteDistribution()
        d2 = DiscreteDistribution()

        self.assertEqual(d1, d2)

    def test_equality_different_types(self):
        """Test equality with different type returns False."""
        dist = DiscreteDistribution([1, 2])

        self.assertNotEqual(dist, [1, 2])
        self.assertNotEqual(dist, {'1': 1})

    # Tests for __hash__()
    def test_hash_consistent(self):
        """Test that hash is consistent."""
        dist = DiscreteDistribution([1, 2, 3])

        hash1 = hash(dist)
        hash2 = hash(dist)

        self.assertEqual(hash1, hash2)

    def test_hash_equal_objects_same_hash(self):
        """Test that equal distributions have the same hash."""
        d1 = DiscreteDistribution([1, 2, 3])
        d2 = DiscreteDistribution([1, 2, 3])

        self.assertEqual(hash(d1), hash(d2))

    def test_hash_different_values_different_hash(self):
        """Test that distributions with different values have different hashes."""
        d1 = DiscreteDistribution([1, 2, 3])
        d2 = DiscreteDistribution([1, 2, 4])

        self.assertNotEqual(hash(d1), hash(d2))

    def test_distribution_in_set(self):
        """Test that distributions can be used in sets."""
        d1 = DiscreteDistribution([1, 2])
        d2 = DiscreteDistribution([3, 4])
        d3 = DiscreteDistribution([1, 2])  # Same as d1

        dist_set = {d1, d2, d3}

        self.assertEqual(len(dist_set), 2)
        self.assertIn(d1, dist_set)

    # Tests for unary operators
    def test_abs_positive_values(self):
        """Test absolute value with positive values."""
        dist = DiscreteDistribution([1, 2, 3])

        result = abs(dist)

        self.assertEqual(result.densityMap, {1: 1, 2: 1, 3: 1})

    def test_abs_negative_values(self):
        """Test absolute value with negative values."""
        dist = DiscreteDistribution([-1, -2, 1])

        result = abs(dist)

        self.assertEqual(result.densityMap, {1: 2, 2: 1})

    def test_abs_mixed_values(self):
        """Test absolute value with mixed values."""
        dist = DiscreteDistribution([-3, -2, 1])

        result = abs(dist)

        self.assertEqual(result.densityMap, {1: 1, 2: 1, 3: 1})

    def test_negation(self):
        """Test negation operation."""
        dist = DiscreteDistribution([1, 2, 3])

        result = -dist

        self.assertEqual(result.densityMap, {-1: 1, -2: 1, -3: 1})

    def test_invert(self):
        """Test bitwise NOT operation."""
        dist = DiscreteDistribution([1, 2, 3])

        result = ~dist

        self.assertEqual(result.densityMap, {-2: 1, -3: 1, -4: 1})

    # Tests for arithmetic operators with primitives
    def test_add_primitive(self):
        """Test addition with primitive value."""
        dist = DiscreteDistribution([1, 2, 3])

        result = dist + 5

        self.assertEqual(result.densityMap, {6: 1, 7: 1, 8: 1})

    def test_sub_primitive(self):
        """Test subtraction with primitive value."""
        dist = DiscreteDistribution([5, 6, 7])

        result = dist - 2

        self.assertEqual(result.densityMap, {3: 1, 4: 1, 5: 1})

    def test_mul_primitive(self):
        """Test multiplication with primitive value."""
        dist = DiscreteDistribution([1, 2, 3])

        result = dist * 3

        self.assertEqual(result.densityMap, {3: 1, 6: 1, 9: 1})

    def test_truediv_primitive(self):
        """Test true division with primitive value."""
        dist = DiscreteDistribution([6, 8, 10])

        result = dist / 2

        self.assertEqual(result.densityMap, {3.0: 1, 4.0: 1, 5.0: 1})

    def test_floordiv_primitive(self):
        """Test floor division with primitive value."""
        dist = DiscreteDistribution([7, 8, 9])

        result = dist // 2

        self.assertEqual(result.densityMap, {3: 1, 4: 1})

    def test_mod_primitive(self):
        """Test modulo with primitive value."""
        dist = DiscreteDistribution([5, 7, 9])

        result = dist % 3

        self.assertEqual(result.densityMap, {0: 1, 1: 1, 2: 1})

    def test_pow_primitive(self):
        """Test power with primitive value."""
        dist = DiscreteDistribution([2, 3])

        result = dist ** 2

        self.assertEqual(result.densityMap, {4: 1, 9: 1})

    # Tests for arithmetic operators with distributions (convolution)
    def test_add_distribution(self):
        """Test addition with another distribution."""
        d1 = DiscreteDistribution([1, 2])
        d2 = DiscreteDistribution([10, 20])

        result = d1 + d2

        self.assertEqual(result.densityMap, {11: 1, 21: 1, 12: 1, 22: 1})

    def test_sub_distribution(self):
        """Test subtraction with another distribution."""
        d1 = DiscreteDistribution([5, 10])
        d2 = DiscreteDistribution([1, 2])

        result = d1 - d2

        self.assertEqual(result.densityMap, {4: 1, 3: 1, 9: 1, 8: 1})

    def test_mul_distribution(self):
        """Test multiplication with another distribution."""
        d1 = DiscreteDistribution([2, 3])
        d2 = DiscreteDistribution([5, 10])

        result = d1 * d2

        self.assertEqual(result.densityMap, {10: 1, 20: 1, 15: 1, 30: 1})

    def test_truediv_distribution(self):
        """Test true division with another distribution."""
        d1 = DiscreteDistribution([10, 20])
        d2 = DiscreteDistribution([2, 4])

        result = d1 / d2

        expected_values = {5.0, 2.5, 10.0, 5.0}
        self.assertEqual(set(result.densityMap.keys()), expected_values)

    def test_floordiv_distribution(self):
        """Test floor division with another distribution."""
        d1 = DiscreteDistribution([10, 12])
        d2 = DiscreteDistribution([3, 4])

        result = d1 // d2

        self.assertIn(3, result.densityMap)
        self.assertIn(2, result.densityMap)

    # Tests for clone()
    def test_clone_creates_new_object(self):
        """Test that clone creates a new object."""
        original = DiscreteDistribution([1, 2, 3])
        cloned = original.clone()

        self.assertIsNot(original, cloned)
        self.assertIsNot(original.densityMap, cloned.densityMap)

    def test_clone_has_same_values(self):
        """Test that cloned object has the same densityMap."""
        original = DiscreteDistribution([1, 1, 2, 3])
        cloned = original.clone()

        self.assertEqual(original.densityMap, cloned.densityMap)

    def test_clone_equals_original(self):
        """Test that cloned object equals original."""
        original = DiscreteDistribution([1, 2, 3])
        cloned = original.clone()

        self.assertEqual(original, cloned)

    def test_clone_modify_not_affecting_original(self):
        """Test that modifying clone doesn't affect original."""
        original = DiscreteDistribution([1, 2])
        cloned = original.clone()

        cloned.densityMap[3] = 1

        self.assertNotIn(3, original.densityMap)

    def test_clone_empty_distribution(self):
        """Test that clone works with empty distribution."""
        original = DiscreteDistribution()
        cloned = original.clone()

        self.assertEqual(original, cloned)
        self.assertEqual(cloned.densityMap, {})

    # Tests for fromDict()
    def test_from_dict_with_values_only(self):
        """Test deserialization with values only."""
        data = {'values': [1, 2, 3]}

        dist = DiscreteDistribution.fromDict(data)

        self.assertEqual(dist.densityMap, {1: 1, 2: 1, 3: 1})

    def test_from_dict_with_values_and_densities(self):
        """Test deserialization with values and densities."""
        data = {'values': [1, 2, 3], 'densities': [2, 1, 3]}

        dist = DiscreteDistribution.fromDict(data)

        self.assertEqual(dist.densityMap, {1: 2, 2: 1, 3: 3})

    def test_from_dict_empty_values(self):
        """Test deserialization with empty values."""
        data = {'values': []}

        dist = DiscreteDistribution.fromDict(data)

        self.assertEqual(dist.densityMap, {})

    # Tests for toDict()
    def test_to_dict_all_uniform_densities(self):
        """Test serialization when all densities are 1."""
        dist = DiscreteDistribution([1, 2, 3])

        data = dist.toDict()

        self.assertEqual(data['values'], [1, 2, 3])
        self.assertNotIn('densities', data)

    def test_to_dict_non_uniform_densities(self):
        """Test serialization with non-uniform densities."""
        dist = DiscreteDistribution([1, 1, 2, 3])

        data = dist.toDict()

        self.assertEqual(data['values'], [1, 2, 3])
        self.assertEqual(data['densities'], [2, 1, 1])

    def test_to_dict_empty(self):
        """Test serialization of empty distribution."""
        dist = DiscreteDistribution()

        data = dist.toDict()

        self.assertEqual(data['values'], [])
        self.assertNotIn('densities', data)

    # Tests for round-trip serialization
    def test_to_and_from_dict_round_trip(self):
        """Test that toDict and fromDict are inverses."""
        original = DiscreteDistribution([1, 2, 3])

        data = original.toDict()
        restored = DiscreteDistribution.fromDict(data)

        self.assertEqual(original, restored)

    def test_round_trip_with_densities(self):
        """Test round-trip with non-uniform densities."""
        original = DiscreteDistribution([1, 1, 2, 2, 2, 3])

        data = original.toDict()
        restored = DiscreteDistribution.fromDict(data)

        self.assertEqual(original, restored)

    def test_round_trip_empty(self):
        """Test round-trip with empty distribution."""
        original = DiscreteDistribution()

        data = original.toDict()
        restored = DiscreteDistribution.fromDict(data)

        self.assertEqual(original, restored)

    # Tests for values()
    def test_values_returns_unique_sorted(self):
        """Test that values returns sorted unique samples."""
        dist = DiscreteDistribution([3, 1, 2, 1])

        result = dist.values()

        self.assertEqual(result, [1, 2, 3])

    def test_values_empty_distribution(self):
        """Test values on empty distribution."""
        dist = DiscreteDistribution()

        result = dist.values()

        self.assertEqual(result, [])

    # Tests for samples()
    def test_samples_returns_all_with_duplicates(self):
        """Test that samples returns all samples with duplicates."""
        dist = DiscreteDistribution([1, 1, 2, 3])

        result = dist.samples()

        self.assertEqual(len(result), 4)
        self.assertEqual(result.count(1), 2)
        self.assertEqual(result.count(2), 1)
        self.assertEqual(result.count(3), 1)

    def test_samples_empty_distribution(self):
        """Test samples on empty distribution."""
        dist = DiscreteDistribution()

        result = dist.samples()

        self.assertEqual(result, [])


if __name__ == '__main__':
    unittest.main()
