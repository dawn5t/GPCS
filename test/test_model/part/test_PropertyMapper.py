#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 18:48:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.PropertyMapper import BasePropertyMapper
from model.quantity.Measure import BaseMeasure
from model.part.PropertyException import \
    PropertyNotDeterminedException, PropertyNameAmbiguousException


class TestBasePropertyMapper(unittest.TestCase):
    """
    The test cases for BasePropertyMapper.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.measure1 = BaseMeasure('strength', 100, 'a.u.')
        self.measure2 = BaseMeasure('STRENGTH', 200, 'a.u.')
        self.measure3 = BaseMeasure('efficiency', 50, '%')
        self.measure4 = BaseMeasure('', 75, 'count')
        self.measure5 = BaseMeasure('StReNgTh', 150, 'a.u.')

    # Tests for __init__()
    def test_initialization_with_default_target_properties(self):
        """Test initialization with default target properties."""
        mapper = BasePropertyMapper()

        self.assertIsNone(mapper.targetProperties)

    def test_initialization_with_custom_target_properties(self):
        """Test initialization with custom target properties."""
        target_props = ['strength', 'efficiency']
        mapper = BasePropertyMapper(targetProperties=target_props)

        self.assertEqual(mapper.targetProperties, target_props)

    def test_initialization_with_empty_list(self):
        """Test initialization with empty target properties list."""
        mapper = BasePropertyMapper(targetProperties=[])

        self.assertEqual(mapper.targetProperties, [])

    # Tests for setTargetProperties()
    def test_set_target_properties(self):
        """Test setting target properties."""
        mapper = BasePropertyMapper()
        new_targets = ['promoter_strength', 'terminator_efficacy']

        mapper.setTargetProperties(new_targets)

        self.assertEqual(mapper.targetProperties, new_targets)

    def test_set_target_properties_to_none(self):
        """Test setting target properties to None."""
        mapper = BasePropertyMapper(targetProperties=['strength'])

        mapper.setTargetProperties(None)

        self.assertIsNone(mapper.targetProperties)

    def test_set_target_properties_to_empty_list(self):
        """Test setting target properties to empty list."""
        mapper = BasePropertyMapper(targetProperties=['strength'])

        mapper.setTargetProperties([])

        self.assertEqual(mapper.targetProperties, [])

    # Tests for nameFromMeasures() - single property
    def test_name_from_measures_single_measure(self):
        """Test getting property name from single measure."""
        mapper = BasePropertyMapper()

        result = mapper.nameFromMeasures([self.measure1])

        self.assertEqual(result, 'strength')

    def test_name_from_measures_multiple_same_property(self):
        """Test getting property name from multiple measures with same name."""
        mapper = BasePropertyMapper()

        result = mapper.nameFromMeasures([self.measure1, self.measure2])

        self.assertEqual(result, 'strength')  # Case-insensitive

    def test_name_from_measures_case_insensitive(self):
        """Test that property names are case-insensitive."""
        mapper = BasePropertyMapper()

        result = mapper.nameFromMeasures([self.measure5])

        self.assertEqual(result, 'strength')  # Lowercased

    def test_name_from_measures_with_whitespace(self):
        """Test handling of whitespace in measure names."""
        mapper = BasePropertyMapper()
        measure_with_space = BaseMeasure(' strength ', 100)

        result = mapper.nameFromMeasures([measure_with_space])

        self.assertEqual(result, 'strength')  # Whitespace stripped

    # Tests for nameFromMeasures() - exceptions
    def test_name_from_measures_no_valid_names_raises(self):
        """Test that no valid measure names raises exception."""
        mapper = BasePropertyMapper()
        empty_measure = BaseMeasure('', 100)

        with self.assertRaises(PropertyNotDeterminedException):
            mapper.nameFromMeasures([empty_measure])

    def test_name_from_measures_empty_list_raises(self):
        """Test that empty measure list raises exception."""
        mapper = BasePropertyMapper()

        with self.assertRaises(PropertyNotDeterminedException):
            mapper.nameFromMeasures([])

    def test_name_from_measures_ambiguous_properties_raises(self):
        """Test that multiple different property names raises exception."""
        mapper = BasePropertyMapper()

        with self.assertRaises(PropertyNameAmbiguousException):
            mapper.nameFromMeasures([self.measure1, self.measure3])

    # Tests for nameFromMeasures() - with target properties filter
    def test_name_from_measures_with_matching_target(self):
        """Test nameFromMeasures with matching target property."""
        mapper = BasePropertyMapper(targetProperties=['strength'])

        result = mapper.nameFromMeasures([self.measure1])

        self.assertEqual(result, 'strength')

    def test_name_from_measures_with_nonmatching_target_raises(self):
        """Test that non-matching target property raises exception."""
        mapper = BasePropertyMapper(targetProperties=['efficiency'])

        with self.assertRaises(PropertyNotDeterminedException):
            # 'strength' not in targets
            mapper.nameFromMeasures([self.measure1])

    def test_name_from_measures_with_multiple_targets(self):
        """Test nameFromMeasures when only one measure matches multiple targets."""
        mapper = BasePropertyMapper(targetProperties = 
                                    ['strength', 'binding_affinity'])

        result = mapper.nameFromMeasures([self.measure1])

        self.assertEqual(result, 'strength')

    def test_name_from_measures_with_multiple_targets_case_insensitive(self):
        """Test that target property matching is case-insensitive."""
        mapper = BasePropertyMapper(targetProperties=['STRENGTH', 'EFFICACY'])

        result = mapper.nameFromMeasures([self.measure1])

        self.assertEqual(result, 'strength')

    # Tests for namesFromMeasures() - basic functionality
    def test_names_from_measures_single_measure(self):
        """Test getting property name mapping from single measure."""
        mapper = BasePropertyMapper()

        result = mapper.namesFromMeasures([self.measure1])

        self.assertIn('strength', result)
        self.assertEqual(len(result['strength']), 1)

    def test_names_from_measures_multiple_same_property(self):
        """Test grouping measures by same property name."""
        mapper = BasePropertyMapper()

        result = mapper.namesFromMeasures([self.measure1, self.measure2])

        self.assertIn('strength', result)
        self.assertEqual(len(result['strength']), 2)

    def test_names_from_measures_multiple_properties(self):
        """Test mapping for multiple different property names."""
        mapper = BasePropertyMapper()

        result = mapper.namesFromMeasures([self.measure1, self.measure3])

        self.assertIn('strength', result)
        self.assertIn('efficiency', result)
        self.assertEqual(len(result['strength']), 1)
        self.assertEqual(len(result['efficiency']), 1)

    def test_names_from_measures_excludes_empty_names(self):
        """Test that empty measure names are excluded from mapping."""
        mapper = BasePropertyMapper()
        valid_measure = BaseMeasure('strength', 100)
        empty_measure = BaseMeasure('', 50)

        result = mapper.namesFromMeasures([valid_measure, empty_measure])

        self.assertIn('strength', result)
        self.assertNotIn('', result)

    def test_names_from_measures_empty_list_returns_empty_dict(self):
        """Test that empty measure list returns empty dict."""
        mapper = BasePropertyMapper()

        result = mapper.namesFromMeasures([])

        self.assertEqual(result, {})

    # Tests for namesFromMeasures() - with target properties filter
    def test_names_from_measures_with_matching_target(self):
        """Test namesFromMeasures filters to matching target."""
        mapper = BasePropertyMapper(targetProperties=['strength'])

        result = mapper.namesFromMeasures([self.measure1, self.measure3])

        self.assertIn('strength', result)
        self.assertNotIn('efficiency', result)

    def test_names_from_measures_with_nonmatching_target(self):
        """Test namesFromMeasures with non-matching target."""
        mapper = BasePropertyMapper(targetProperties=['other_prop'])

        result = mapper.namesFromMeasures([self.measure1])

        self.assertEqual(result, {})

    def test_names_from_measures_with_multiple_targets(self):
        """Test namesFromMeasures with multiple target properties."""
        mapper = BasePropertyMapper(targetProperties = 
                                    ['strength', 'efficiency'])

        result = mapper.namesFromMeasures([self.measure1, self.measure3])

        self.assertIn('strength', result)
        self.assertIn('efficiency', result)

    def test_names_from_measures_target_case_insensitive(self):
        """Test that target matching is case-insensitive."""
        mapper = BasePropertyMapper(targetProperties=['STRENGTH'])

        result = mapper.namesFromMeasures([self.measure1])

        self.assertIn('strength', result)

    # Tests for edge cases
    def test_names_from_measures_only_empty_measures(self):
        """Test mapping with only empty-named measures."""
        mapper = BasePropertyMapper()
        empty_measures = [BaseMeasure('', 10), BaseMeasure('', 20)]

        result = mapper.namesFromMeasures(empty_measures)

        self.assertEqual(result, {})


if __name__ == '__main__':
    unittest.main()
