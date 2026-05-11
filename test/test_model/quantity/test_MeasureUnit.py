#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May  7 16:47:02 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.quantity.MeasureUnit import \
    BaseMeasureUnit, CompoundMeasureUnit, UnitPrefix


class TestUnitPrefix(unittest.TestCase):
    """
    The test cases for UnitPrefix.
    """
    # Tests for __init__()
    def test_initialization_with_valid_prefix(self):
        measure = UnitPrefix('m', 1E-3)

        self.assertEqual(measure.name, 'm')
        self.assertEqual(measure.factor, 1E-3)

    def test_initialization_with_milli_factor(self):
        measure = UnitPrefix('n', 1E-9)

        self.assertEqual(measure.name, 'n')
        self.assertEqual(measure.factor, 1E-9)

    # Tests for __eq__()
    def test_equality_identical_prefixes(self):
        p1 = UnitPrefix('m', 1E-3)
        p2 = UnitPrefix('m', 1E-3)

        self.assertEqual(p1, p2)

    def test_equality_different_factor(self):
        p1 = UnitPrefix('m', 1E-3)
        p2 = UnitPrefix('n', 1E-9)

        self.assertNotEqual(p1, p2)

    def test_equality_different_type(self):
        measure = UnitPrefix('k', 1E3)

        self.assertNotEqual(measure, "not a prefix")
        self.assertNotEqual(measure, 1000)

    # Tests for __hash__()
    def test_hash_consistent(self):
        prefix = UnitPrefix('m', 1E-3)

        hash1 = hash(prefix)
        hash2 = hash(prefix)

        self.assertEqual(hash1, hash2)

    def test_hash_equal_objects_same_hash(self):
        p1 = UnitPrefix('m', 1E-3)
        p2 = UnitPrefix('m', 1E-3)

        self.assertEqual(hash(p1), hash(p2))

    # Tests for __str__()
    def test_str_returns_name(self):
        prefix = UnitPrefix('m', 1E-3)

        self.assertEqual(str(prefix), 'm')

    def test_str_with_micro_symbol(self):
        prefix = UnitPrefix('μ', 1E-6)

        self.assertEqual(str(prefix), 'μ')

    # Tests for clone()
    def test_clone_creates_new_object(self):
        original = UnitPrefix('k', 1E3)
        cloned = original.clone()

        self.assertIsNot(original, cloned)

    def test_clone_has_same_values(self):
        original = UnitPrefix('M', 1E6)
        cloned = original.clone()

        self.assertEqual(original.name, cloned.name)
        self.assertEqual(original.factor, cloned.factor)

    def test_clone_equals_original(self):
        original = UnitPrefix('n', 1E-9)
        cloned = original.clone()

        self.assertEqual(original, cloned)

    # Tests for fromFactor()
    def test_from_factor_returns_prefix(self):
        prefix = UnitPrefix.fromFactor(1E-3)

        self.assertIsNotNone(prefix)
        self.assertEqual(prefix.factor, 1E-3)
        self.assertEqual(prefix.name, 'm')

    def test_from_factor_with_kilo(self):
        prefix = UnitPrefix.fromFactor(1E9)

        self.assertIsNotNone(prefix)
        self.assertEqual(prefix.factor, 1E9)
        self.assertEqual(prefix.name, 'G')

    def test_from_factor_returns_none_for_invalid(self):
        prefix = UnitPrefix.fromFactor(1E-7)

        self.assertIsNone(prefix)

    # Tests for fromString()
    def test_from_string_with_valid_prefix(self):
        prefix = UnitPrefix.fromString('m')

        self.assertIsNotNone(prefix)
        self.assertEqual(prefix.name, 'm')
        self.assertEqual(prefix.factor, 1E-3)

    def test_from_string_with_micro_u(self):
        prefix = UnitPrefix.fromString('u')

        self.assertIsNotNone(prefix)
        self.assertEqual(prefix.factor, 1E-6)

    def test_from_string_returns_none_for_invalid(self):
        prefix = UnitPrefix.fromString('x')

        self.assertIsNone(prefix)


class TestBaseMeasureUnit(unittest.TestCase):
    """
    The test cases for BaseMeasureUnit.
    """
    # Tests for __init__()
    def test_initialization_with_all_params(self):
        prefix = UnitPrefix('m', 1E-3)
        unit = BaseMeasureUnit('V', 1, prefix)

        self.assertEqual(unit.name, 'V')
        self.assertEqual(unit.power, 1)
        self.assertEqual(unit.prefix, prefix)

    def test_initialization_with_default_power(self):
        unit = BaseMeasureUnit('A')

        self.assertEqual(unit.name, 'A')
        self.assertEqual(unit.power, 1)
        self.assertIsNone(unit.prefix)

    def test_initialization_with_custom_power(self):
        unit = BaseMeasureUnit('m', -1)

        self.assertEqual(unit.name, 'm')
        self.assertEqual(unit.power, -1)

    # Tests for __eq__()
    def test_equality_identical_units(self):
        prefix = UnitPrefix('m', 1E-3)
        u1 = BaseMeasureUnit('V', 1, prefix)
        u2 = BaseMeasureUnit('V', 1, prefix)

        self.assertEqual(u1, u2)

    def test_equality_different_name(self):
        u1 = BaseMeasureUnit('V', 1)
        u2 = BaseMeasureUnit('A', 1)

        self.assertNotEqual(u1, u2)

    def test_equality_different_power(self):
        u1 = BaseMeasureUnit('m', 1)
        u2 = BaseMeasureUnit('m', -1)

        self.assertNotEqual(u1, u2)

    def test_equality_different_prefix(self):
        p1 = UnitPrefix('m', 1E-3)
        p2 = UnitPrefix('k', 1E3)
        u1 = BaseMeasureUnit('V', 1, p1)
        u2 = BaseMeasureUnit('V', 1, p2)

        self.assertNotEqual(u1, u2)

    def test_equality_different_type(self):
        unit = BaseMeasureUnit('F', 1)

        self.assertNotEqual(unit, "not a unit")
        self.assertNotEqual(unit, {'name': 'F'})

    # Tests for __hash__()
    def test_hash_consistent(self):
        unit = BaseMeasureUnit('s', 1)

        hash1 = hash(unit)
        hash2 = hash(unit)

        self.assertEqual(hash1, hash2)

    def test_hash_equal_objects_same_hash(self):
        u1 = BaseMeasureUnit('Ω', 1)
        u2 = BaseMeasureUnit('Ω', 1)

        self.assertEqual(hash(u1), hash(u2))

    # Tests for __str__()
    def test_str_without_prefix_or_power(self):
        unit = BaseMeasureUnit('V')

        self.assertEqual(str(unit), 'V')

    def test_str_with_prefix(self):
        prefix = UnitPrefix('m', 1E-3)
        unit = BaseMeasureUnit('A', 1, prefix)

        self.assertEqual(str(unit), 'mA')

    def test_str_with_positive_power(self):
        unit = BaseMeasureUnit('m', 2)

        self.assertEqual(str(unit), 'm^2')

    def test_str_with_negative_power(self):
        unit = BaseMeasureUnit('s', -1)

        self.assertEqual(str(unit), 's^(-1)')

    def test_str_with_prefix_and_power(self):
        prefix = UnitPrefix('k', 1E3)
        unit = BaseMeasureUnit('V', -2, prefix)

        self.assertEqual(str(unit), 'kV^(-2)')

    # Tests for clone()
    def test_clone_creates_new_object(self):
        original = BaseMeasureUnit('W', 1)
        cloned = original.clone()

        self.assertIsNot(original, cloned)

    def test_clone_has_same_values(self):
        prefix = UnitPrefix('n', 1E-9)
        original = BaseMeasureUnit('L', -1, prefix)
        cloned = original.clone()

        self.assertEqual(original.name, cloned.name)
        self.assertEqual(original.power, cloned.power)
        self.assertEqual(original.prefix, cloned.prefix)

    def test_clone_equals_original(self):
        original = BaseMeasureUnit('Hz', 1)
        cloned = original.clone()

        self.assertEqual(original, cloned)

    # Tests for fromString()
    def test_from_string_simple_unit(self):
        unit = BaseMeasureUnit.fromString('V')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'V')
        self.assertEqual(unit.name, 'V')
        self.assertEqual(unit.power, 1)

    def test_from_string_with_prefix(self):
        unit = BaseMeasureUnit.fromString('mA')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'mA')
        self.assertEqual(unit.prefix.name, 'm')

    def test_from_string_with_positive_power(self):
        unit = BaseMeasureUnit.fromString('m^2')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'm^2')
        self.assertEqual(unit.power, 2)

    def test_from_string_with_negative_power(self):
        unit = BaseMeasureUnit.fromString('s^(-1)')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 's^(-1)')
        self.assertEqual(unit.power, -1)

    def test_from_string_round_trip(self):
        original_str = 'kV'
        unit = BaseMeasureUnit.fromString(original_str)
        result_str = str(unit)

        self.assertEqual(original_str, result_str)

    # Tests for similarTo()
    def test_similar_to_same_name(self):
        u1 = BaseMeasureUnit('m', 1)
        u2 = BaseMeasureUnit('m', -1)

        self.assertTrue(u1.similarTo(u2))

    def test_similar_to_different_name(self):
        u1 = BaseMeasureUnit('V', 1)
        u2 = BaseMeasureUnit('A', 1)

        self.assertFalse(u1.similarTo(u2))


class TestCompoundMeasureUnit(unittest.TestCase):
    """
    The test cases for CompoundMeasureUnit.
    """
    # Tests for __init__()
    def test_initialization_with_components(self):
        c1 = BaseMeasureUnit('A', 1)
        c2 = BaseMeasureUnit('s', 1)
        unit = CompoundMeasureUnit([c1, c2])

        self.assertEqual(len(unit.components), 2)
        self.assertEqual(unit.components[0].name, 'A')

    def test_initialization_with_single_component(self):
        c1 = BaseMeasureUnit('V', 1)
        unit = CompoundMeasureUnit([c1])

        self.assertEqual(len(unit.components), 1)

    # Tests for __contains__()
    def test_contains_matching_name(self):
        unit = CompoundMeasureUnit([BaseMeasureUnit('Ω', 1)])

        self.assertTrue(BaseMeasureUnit('Ω') in unit)

    def test_contains_no_match(self):
        unit = CompoundMeasureUnit([BaseMeasureUnit('Hz', 1)])

        self.assertFalse(BaseMeasureUnit('V') in unit)

    # Tests for __eq__()
    def test_equality_identical_compounds(self):
        u1 = CompoundMeasureUnit([BaseMeasureUnit('m', 1)])
        u2 = CompoundMeasureUnit([BaseMeasureUnit('m', 1)])

        self.assertEqual(u1, u2)

    def test_equality_different_components(self):
        u1 = CompoundMeasureUnit([BaseMeasureUnit('V', 1)])
        u2 = CompoundMeasureUnit([BaseMeasureUnit('A', 1)])

        self.assertNotEqual(u1, u2)

    # Tests for __hash__()
    def test_hash_consistent(self):
        unit = CompoundMeasureUnit([BaseMeasureUnit('J', 1)])

        hash1 = hash(unit)
        hash2 = hash(unit)

        self.assertEqual(hash1, hash2)

    # Tests for __str__()
    def test_str_single_component(self):
        unit = CompoundMeasureUnit([BaseMeasureUnit('V', 1)])

        self.assertEqual(str(unit), 'V')

    def test_str_positive_power_components(self):
        prefix = UnitPrefix('m', 1E-3)
        u1 = BaseMeasureUnit('A', 1, prefix)
        u2 = BaseMeasureUnit('s', 1)
        unit = CompoundMeasureUnit([u1, u2])

        self.assertEqual(str(unit), 'mA.s')

    def test_str_with_negative_power_component(self):
        u1 = BaseMeasureUnit('A', 1)
        u2 = BaseMeasureUnit('V', -1)
        unit = CompoundMeasureUnit([u1, u2])

        self.assertEqual(str(unit), 'A/V')

    def test_str_negative_power_first(self):
        u1 = BaseMeasureUnit('s', -1)
        unit = CompoundMeasureUnit([u1])

        self.assertEqual(str(unit), '1/s')

    # Tests for clone()
    def test_clone_creates_new_object(self):
        original = CompoundMeasureUnit([BaseMeasureUnit('W', 1)])
        cloned = original.clone()

        self.assertIsNot(original, cloned)

    def test_clone_has_same_components(self):
        c1 = BaseMeasureUnit('kg', 1)
        c2 = BaseMeasureUnit('m', -2)
        original = CompoundMeasureUnit([c1, c2])
        cloned = original.clone()

        self.assertEqual(len(cloned.components), 2)
        self.assertIsNot(cloned.components, original.components)

    # Tests for fromString()
    def test_from_string_single_component(self):
        unit = CompoundMeasureUnit.fromString('V')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'V')

    def test_from_string_dot_separated_components(self):
        unit = CompoundMeasureUnit.fromString('A.s^2')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'A.s^2')

    def test_from_string_with_division(self):
        unit = CompoundMeasureUnit.fromString('m/s')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'm/s')

    def test_from_string_prefix_component(self):
        unit = CompoundMeasureUnit.fromString('mA.V')

        self.assertIsNotNone(unit)
        self.assertEqual(str(unit), 'mA.V')


if __name__ == '__main__':
    unittest.main()
