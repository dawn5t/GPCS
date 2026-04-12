#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 18:46:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.DerivedPropertyMapper import \
    DerivedPropertyMapper, StrengthMapper
from model.part.PropertyMapper import BasePropertyMapper
from model.quantity.Measure import BaseMeasure


class TestDerivedPropertyMapper(unittest.TestCase):
    """Unit tests for DerivedPropertyMapper class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.measure1 = BaseMeasure('strength', 100, 'a.u.')
        self.measure2 = BaseMeasure('concentration', 5, 'mM')
        self.measure3 = BaseMeasure('binding_affinity', 2.5, 'nM')
        self.all_measures = [self.measure1, self.measure2, self.measure3]

    # Tests for __init__()
    def test_initialization_with_defaults(self):
        """Test initialization with default parameters."""
        mapper = DerivedPropertyMapper()

        self.assertIsNone(mapper.targetProperties)
        self.assertIsNone(mapper.sourceMeasures)

    def test_initialization_with_custom_params(self):
        """
        Test initialization with custom target properties and source measures.
        """
        mapper = DerivedPropertyMapper(
            targetProperties=['strength'],
            sourceMeasures=['strength', 'concentration']
        )

        self.assertEqual(mapper.targetProperties, ['strength'])
        self.assertEqual(mapper.sourceMeasures, ['strength', 'concentration'])

    # Tests for setSourceMeasures()
    def test_set_source_measures(self):
        """Test setting source measures."""
        mapper = DerivedPropertyMapper()
        new_sources = ['expression', 'growth_rate']

        mapper.setSourceMeasures(new_sources)

        self.assertEqual(mapper.sourceMeasures, new_sources)

    def test_set_source_measures_to_none(self):
        """Test setting source measures to None."""
        mapper = DerivedPropertyMapper(sourceMeasures=['strength'])

        mapper.setSourceMeasures(None)

        self.assertIsNone(mapper.sourceMeasures)

    # Tests for namesFromMeasures() - without sourceMeasures
    def test_names_from_measures_without_source_measures(self):
        """Test namesFromMeasures when sourceMeasures is None."""
        mapper = DerivedPropertyMapper()

        result = mapper.namesFromMeasures(self.all_measures)

        self.assertIn('strength', result)
        self.assertIn('concentration', result)
        self.assertIn('binding_affinity', result)

    def test_names_from_measures_without_source_with_target(self):
        """
        Test namesFromMeasures filters by target when sourceMeasures is None.
        """
        mapper = DerivedPropertyMapper(
            targetProperties=['strength', 'concentration']
        )

        result = mapper.namesFromMeasures(self.all_measures)

        self.assertIn('strength', result)
        self.assertIn('concentration', result)
        self.assertNotIn('binding_affinity', result)

    def test_names_from_measures_with_source_no_target(self):
        """
        Test filtering measures by source when only sourceMeasures is set.
        """
        mapper = DerivedPropertyMapper(
            sourceMeasures=['strength']
        )

        result = mapper.namesFromMeasures(self.all_measures)

        self.assertIn('strength', result)
        self.assertEqual(len(result['strength']), 1)
        self.assertEqual(len(result.get('concentration', [])), 0)

    def test_names_from_measures_with_multiple_source_no_target(self):
        """Test filtering with multiple source measures."""
        mapper = DerivedPropertyMapper(
            sourceMeasures=['strength', 'binding_affinity']
        )

        result = mapper.namesFromMeasures(self.all_measures)

        self.assertIn('strength', result)
        self.assertIn('binding_affinity', result)
        self.assertEqual(len(result.get('concentration', [])), 0)

    def test_names_from_measures_with_both_target_and_source(self):
        """Test mapping with both target properties and source measures set."""
        mapper = DerivedPropertyMapper(
            targetProperties=['strength', 'efficiency'],
            sourceMeasures=['strength']
        )

        result = mapper.namesFromMeasures(self.all_measures)

        self.assertIn('strength', result)
        self.assertIn('efficiency', result)
        self.assertEqual(len(result['strength']), 1)
        # Both targets get matching sources
        self.assertEqual(len(result['efficiency']), 1)

    def test_names_from_measures_with_nonmatching_source(self):
        """Test mapping when no measures match sourceMeasures."""
        mapper = DerivedPropertyMapper(
            targetProperties=['strength'],
            sourceMeasures=['nonexistent']
        )

        result = mapper.namesFromMeasures(self.all_measures)

        self.assertIn('strength', result)
        self.assertEqual(len(result['strength']), 0)

    # Test inheritance
    def test_derived_is_base_property_mapper(self):
        """Test that DerivedPropertyMapper inherits from BasePropertyMapper."""
        mapper = DerivedPropertyMapper()

        self.assertIsInstance(mapper, BasePropertyMapper)


class TestStrengthMapper(unittest.TestCase):
    """Unit tests for StrengthMapper class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.strength_measure1 = BaseMeasure('strength', 100, 'a.u.')
        self.strength_measure2 = BaseMeasure('strength', 200, 'a.u.')
        self.concentration_measure = BaseMeasure('concentration', 5, 'mM')
        self.other_measure = BaseMeasure('other', 50)
        self.measures = [
            self.strength_measure1, 
            self.strength_measure2, 
            self.concentration_measure,
            self.other_measure
        ]

    # Tests for __init__()
    def test_initialization_with_defaults(self):
        """Test StrengthMapper initialization with defaults."""
        mapper = StrengthMapper()

        self.assertEqual(mapper.targetProperties, ['strength'])
        self.assertEqual(mapper.sourceMeasures, ['strength', 'concentration'])

    def test_initialization_with_custom_params(self):
        """
        Test StrengthMapper with custom strength and normalizing measures.
        """
        mapper = StrengthMapper(
            strengthMeasure='expression_level',
            normalizingMeasure='cell_density'
        )

        self.assertEqual(mapper.sourceMeasures, 
                         ['expression_level', 'cell_density'])

    # Tests for class attribute
    def test_default_target_property_name(self):
        """Test default target property name class attribute."""
        self.assertEqual(StrengthMapper.defaultTargetPropertyName, 'strength')

    # Tests for filterStrengthMeasures()
    def test_filter_strength_measures_basic(self):
        """Test filtering strength measures with default config."""
        mapper = StrengthMapper()

        result = mapper.filterStrengthMeasures(self.measures)

        self.assertEqual(len(result), 2)
        for m in result:
            self.assertEqual(m.name, 'strength')

    def test_filter_strength_measures_with_custom_config(self):
        """Test filtering with custom strength measure name."""
        mapper = StrengthMapper(strengthMeasure='expression_level')
        measures = [
            BaseMeasure('expression_level', 10),
            BaseMeasure('strength', 20)
        ]

        result = mapper.filterStrengthMeasures(measures)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].name, 'expression_level')

    def test_filter_strength_measures_empty_result(self):
        """Test filtering when no measures match."""
        mapper = StrengthMapper()

        result = mapper.filterStrengthMeasures([self.other_measure])

        self.assertEqual(len(result), 0)

    # Tests for filterNormalizingMeasures()
    def test_filter_normalizing_measures_basic(self):
        """Test filtering normalizing measures with default config."""
        mapper = StrengthMapper()

        result = mapper.filterNormalizingMeasures(self.measures)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].name, 'concentration')

    def test_filter_normalizing_measures_with_custom_config(self):
        """Test filtering with custom normalizing measure name."""
        mapper = StrengthMapper(normalizingMeasure='cell_density')
        measures = [
            BaseMeasure('concentration', 5),
            BaseMeasure('cell_density', 100)
        ]

        result = mapper.filterNormalizingMeasures(measures)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].name, 'cell_density')

    def test_filter_normalizing_measures_empty_result(self):
        """Test filtering when no measures match."""
        mapper = StrengthMapper()

        result = mapper.filterNormalizingMeasures([self.other_measure])

        self.assertEqual(len(result), 0)

    # Tests for strengthMeasureName()
    def test_strength_measure_name_default(self):
        """Test getting strength measure name with defaults."""
        mapper = StrengthMapper()

        result = mapper.strengthMeasureName()

        self.assertEqual(result, 'strength')

    def test_strength_measure_name_custom(self):
        """Test getting strength measure name with custom config."""
        mapper = StrengthMapper(strengthMeasure='custom_strength')

        result = mapper.strengthMeasureName()

        self.assertEqual(result, 'custom_strength')

    def test_strength_measure_name_empty_source_measures(self):
        """
        Test strength measure name when sourceMeasures is modified to empty.
        """
        mapper = StrengthMapper()
        mapper.sourceMeasures = []

        result = mapper.strengthMeasureName()

        self.assertEqual(result, 'strength')  # Falls back to default

    # Tests for normalizingMeasureName()
    def test_normalizing_measure_name_default(self):
        """Test getting normalizing measure name with defaults."""
        mapper = StrengthMapper()

        result = mapper.normalizingMeasureName()

        self.assertEqual(result, 'concentration')

    def test_normalizing_measure_name_custom(self):
        """Test getting normalizing measure name with custom config."""
        mapper = StrengthMapper(normalizingMeasure='custom_normalizer')

        result = mapper.normalizingMeasureName()

        self.assertEqual(result, 'custom_normalizer')

    def test_normalizing_measure_name_empty_source_measures(self):
        """
        Test normalizing measure name when sourceMeasures has only one element.
        """
        mapper = StrengthMapper(strengthMeasure='only_strength')

        result = mapper.normalizingMeasureName()

        # Falls back to default from super().__init__
        self.assertEqual(result, 'concentration')

    def test_normalizing_measure_name_empty_list(self):
        """Test normalizing measure name with empty sourceMeasures."""
        mapper = StrengthMapper()
        mapper.sourceMeasures = []

        result = mapper.normalizingMeasureName()

        self.assertEqual(result, '')

    # Integration test
    def test_strength_mapper_full_workflow(self):
        """Test complete workflow of StrengthMapper."""
        mapper = StrengthMapper()

        strength_measures = mapper.filterStrengthMeasures(self.measures)
        normalizing_measures = mapper.filterNormalizingMeasures(self.measures)

        self.assertEqual(len(strength_measures), 2)
        self.assertEqual(len(normalizing_measures), 1)
        self.assertEqual(mapper.strengthMeasureName(), 'strength')
        self.assertEqual(mapper.normalizingMeasureName(), 'concentration')


if __name__ == '__main__':
    unittest.main()
