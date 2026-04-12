#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Apr 12 12:58:29 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.calibration.Sampler import PropertySampler
from model.experiment.Measurement import BaseMeasurement
from model.part.PropertyMapper import BasePropertyMapper
from model.quantity.Measure import BaseMeasure


class TestPropertySampler(unittest.TestCase):
    """
    The test cases for PropertySampler.
    """
    # Tests for __init__()
    def test_initialization_with_default_mapper(self):
        """Test creating sampler with default property mapper."""
        sampler = PropertySampler()

        self.assertIsInstance(sampler.propertyMapper, BasePropertyMapper)
        self.assertIsNone(sampler.propertyMapper.targetProperties)

    def test_initialization_with_custom_mapper(self):
        """Test creating sampler with custom property mapper."""
        custom_mapper = BasePropertyMapper(targetProperties=['fluorescence'])
        sampler = PropertySampler(propertyMapper=custom_mapper)

        self.assertIs(sampler.propertyMapper, custom_mapper)
        self.assertEqual(sampler.propertyMapper.targetProperties, ['fluorescence'])

    def test_initialization_with_none_mapper(self):
        """Test creating sampler with None mapper uses default."""
        sampler = PropertySampler(propertyMapper=None)

        self.assertIsInstance(sampler.propertyMapper, BasePropertyMapper)
        self.assertIsNone(sampler.propertyMapper.targetProperties)

    # Tests for groupByProperty()
    def test_group_by_property_empty_samples(self):
        """Test grouping empty sample list returns empty dictionary."""
        sampler = PropertySampler()
        result = sampler.groupByProperty([])

        self.assertIsInstance(result, dict)
        self.assertEqual(len(result), 0)

    def test_group_by_property_single_measurement(self):
        """Test grouping single measurement creates one group."""
        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measurement = BaseMeasurement('M1', result=measure)
        sampler = PropertySampler()

        result = sampler.groupByProperty([measurement])

        self.assertEqual(len(result), 1)
        self.assertIn('fluorescence', result)
        self.assertEqual(len(result['fluorescence']), 1)
        self.assertIs(result['fluorescence'][0], measurement)

    def test_group_by_property_single_property_multiple_measurements(self):
        """Test grouping measurements with same property."""
        measure1 = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measure2 = BaseMeasure('fluorescence', 200.3, 'a.u.')
        measure3 = BaseMeasure('fluorescence', 150.8, 'a.u.')

        measurements = [
            BaseMeasurement('M1', result=measure1),
            BaseMeasurement('M2', result=measure2),
            BaseMeasurement('M3', result=measure3)
        ]
        sampler = PropertySampler()

        result = sampler.groupByProperty(measurements)

        self.assertEqual(len(result), 1)
        self.assertIn('fluorescence', result)
        self.assertEqual(len(result['fluorescence']), 3)

    def test_group_by_property_multiple_properties(self):
        """Test grouping measurements with different properties."""
        measure1 = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measure2 = BaseMeasure('absorbance', 0.85, 'OD')
        measure3 = BaseMeasure('fluorescence', 200.3, 'a.u.')

        measurements = [
            BaseMeasurement('M1', result=measure1),
            BaseMeasurement('M2', result=measure2),
            BaseMeasurement('M3', result=measure3)
        ]
        sampler = PropertySampler()

        result = sampler.groupByProperty(measurements)

        self.assertEqual(len(result), 2)
        self.assertIn('fluorescence', result)
        self.assertIn('absorbance', result)
        self.assertEqual(len(result['fluorescence']), 2)
        self.assertEqual(len(result['absorbance']), 1)

    def test_group_by_property_case_insensitive(self):
        """Test that property names are case-insensitive."""
        measure1 = BaseMeasure('Fluorescence', 100.5, 'a.u.')
        measure2 = BaseMeasure('fluorescence', 200.3, 'a.u.')
        measure3 = BaseMeasure('FLUORESCENCE', 150.8, 'a.u.')

        measurements = [
            BaseMeasurement('M1', result=measure1),
            BaseMeasurement('M2', result=measure2),
            BaseMeasurement('M3', result=measure3)
        ]
        sampler = PropertySampler()

        result = sampler.groupByProperty(measurements)

        # All should be grouped under lowercase name
        self.assertEqual(len(result), 1)
        self.assertIn('fluorescence', result)
        self.assertEqual(len(result['fluorescence']), 3)

    def test_group_by_property_with_whitespace(self):
        """Test that whitespace is stripped from property names."""
        measure1 = BaseMeasure(' fluorescence ', 100.5, 'a.u.')
        measure2 = BaseMeasure('fluorescence', 200.3, 'a.u.')

        measurements = [
            BaseMeasurement('M1', result=measure1),
            BaseMeasurement('M2', result=measure2)
        ]
        sampler = PropertySampler()

        result = sampler.groupByProperty(measurements)

        # Whitespace should be stripped
        self.assertEqual(len(result), 1)
        self.assertIn('fluorescence', result)
        self.assertEqual(len(result['fluorescence']), 2)

    def test_group_by_property_with_empty_name(self):
        """Test that empty measure names are excluded."""
        measure1 = BaseMeasure('', 100.5, 'a.u.')
        measure2 = BaseMeasure('fluorescence', 200.3, 'a.u.')

        measurements = [
            BaseMeasurement('M1', result=measure1),
            BaseMeasurement('M2', result=measure2)
        ]
        sampler = PropertySampler()

        result = sampler.groupByProperty(measurements)

        # Empty name should be excluded
        self.assertEqual(len(result), 1)
        self.assertIn('fluorescence', result)
        self.assertNotIn('', result)

    def test_group_by_property_with_target_properties(self):
        """Test grouping with specific target properties."""
        measure1 = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measure2 = BaseMeasure('absorbance', 0.85, 'OD')
        measure3 = BaseMeasure('growth', 2.5, '1/h')

        measurements = [
            BaseMeasurement('M1', result=measure1),
            BaseMeasurement('M2', result=measure2),
            BaseMeasurement('M3', result=measure3)
        ]
        mapper = BasePropertyMapper(targetProperties=['fluorescence', 'growth'])
        sampler = PropertySampler(propertyMapper=mapper)

        result = sampler.groupByProperty(measurements)

        # Only target properties should be included
        self.assertEqual(len(result), 2)
        self.assertIn('fluorescence', result)
        self.assertIn('growth', result)
        self.assertNotIn('absorbance', result)

    def test_group_by_property_preserves_measurement_objects(self):
        """Test that original measurement objects are preserved in groups."""
        measure1 = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measure2 = BaseMeasure('fluorescence', 200.3, 'a.u.')

        measurements = [
            BaseMeasurement('M1', result=measure1, sampleID='S1'),
            BaseMeasurement('M2', result=measure2, sampleID='S2')
        ]
        sampler = PropertySampler()

        result = sampler.groupByProperty(measurements)

        # Check that original objects are preserved with all attributes
        group = result['fluorescence']
        self.assertEqual(len(group), 2)
        ids = [m.ID for m in group]
        self.assertIn('M1', ids)
        self.assertIn('M2', ids)


if __name__ == '__main__':
    unittest.main()
