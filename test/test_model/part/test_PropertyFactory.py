#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Apr 10 23:08:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.PropertyFactory import \
    BasePropertyFactory, RelativePropertyFactory
from model.part.Property import BaseProperty, RelativeProperty
from model.part.PropertyCollection import PropertyList
from model.part.PropertyException import \
    PropertyValueInvalidException, ReferencePropertyUnmatchedException
from model.part.PropertyMapper import BasePropertyMapper
from model.quantity.Measure import BaseMeasure
from infrastructure.statistics.Function import Mean
from infrastructure.statistics.Filter import BaseStatisticalFilter, CvFilter


class TestBasePropertyFactory(unittest.TestCase):
    """
    The test cases for BasePropertyFactory.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.measure1 = BaseMeasure('strength', 100, 'a.u.')
        self.measure2 = BaseMeasure('strength', 200, 'a.u.')
        self.measure3 = BaseMeasure('background', 10, 'a.u.')
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_with_defaults(self):
        """Test factory initialization with default parameters."""
        factory = BasePropertyFactory()

        self.assertIsNone(factory.calibrationID)
        self.assertIsNotNone(factory.mapper)
        self.assertIsNotNone(factory.statistic)
        self.assertEqual(factory.newDataWeight, 1.0)
        self.assertIsInstance(factory.measureFilter, CvFilter)
        self.assertEqual(factory.measureFilter.maxCV, 0.3)
        self.assertEqual(factory.measureFilter.minSamples, 2)

    def test_initialization_with_custom_mapper(self):
        """Test factory initialization with custom mapper."""
        custom_mapper = BasePropertyMapper()
        factory = BasePropertyFactory(mapper=custom_mapper)

        self.assertEqual(factory.mapper, custom_mapper)

    def test_initialization_with_custom_statistic(self):
        """Test factory initialization with custom statistic."""
        custom_statistic = Mean()
        factory = BasePropertyFactory(statistic=custom_statistic)

        self.assertIsNotNone(factory.statistic)

    def test_initialization_with_data_weight(self):
        """Test factory initialization with custom data weight."""
        factory = BasePropertyFactory(newDataWeight=0.5)

        self.assertEqual(factory.newDataWeight, 0.5)

    def test_set_calibration_id(self):
        """Test setting calibration ID on factory."""
        factory = BasePropertyFactory()
        factory.setCalibrationID(1)

        self.assertEqual(factory.calibrationID, 1)

    def test_create_from_measures_basic(self):
        """Test creating property from measures."""
        factory = BasePropertyFactory(measureFilter=self.noFilter)
        measures = [self.measure1, self.measure2]

        result = factory.createFromMeasures(measures)

        self.assertIsInstance(result, BaseProperty)
        self.assertEqual(result.name, 'strength')
        self.assertEqual(result.value.value, 150.0)  # Mean of 100 and 200

    def test_create_from_measures_with_background(self):
        """Test creating property with background subtraction."""
        factory = BasePropertyFactory(measureFilter=self.noFilter)
        measures = [self.measure1]
        backgrounds = [BaseMeasure('strength', 10, 'a.u.')]

        result = factory.createFromMeasures(measures, backgrounds)

        self.assertEqual(result.value.value, 90.0)  # 100 - 10

    def test_create_from_measures_sets_calibration_id(self):
        """Test that calibration ID is set on created property."""
        factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory.setCalibrationID(1)

        result = factory.createFromMeasures([self.measure1])

        self.assertEqual(result.calibrationID, 1)

    def test_update_from_measures_basic(self):
        """Test updating property with new measures."""
        factory = BasePropertyFactory(measureFilter=self.noFilter)
        existing_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100, 'a.u.')
        )

        result = factory.updateFromMeasures(existing_prop, [self.measure2])

        self.assertEqual(result.value.value, 200.0)  # Full weight to new data

    def test_update_from_measures_with_weight(self):
        """Test updating property with custom data weight."""
        factory = BasePropertyFactory(newDataWeight=0.5, 
                                      measureFilter=self.noFilter)
        existing_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100, 'a.u.')
        )

        result = factory.updateFromMeasures(existing_prop, [self.measure2])

        self.assertEqual(result.value.value, 150.0)  # (100*0.5 + 200*0.5)

    def test_update_from_measures_empty_list(self):
        """Test updating property with empty measure list."""
        factory = BasePropertyFactory(measureFilter=self.noFilter)
        existing_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100, 'a.u.')
        )

        result = factory.updateFromMeasures(existing_prop, [])

        self.assertEqual(result.value.value, 100.0)  # No change

    def test_create_from_measures_with_cv_filter(self):
        """Test that CvFilter removes outliers before calculation."""
        factory = BasePropertyFactory()
        measures = [BaseMeasure('strength', 100, 'a.u.'),
                    BaseMeasure('strength', 105, 'a.u.'),
                    BaseMeasure('strength', 95, 'a.u.')]

        result = factory.createFromMeasures(measures)

        self.assertIsInstance(result, BaseProperty)
        self.assertEqual(result.name, 'strength')
        self.assertEqual(result.value.value, 100.0)  # Mean of filtered values


class TestRelativePropertyFactory(unittest.TestCase):
    """
    The test cases for RelativePropertyFactory.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.measure1 = BaseMeasure('strength', 200, 'a.u.')
        self.measure2 = BaseMeasure('strength', 400, 'a.u.')
        self.reference_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100, 'a.u.')
        )
        self.reference_props = PropertyList({self.reference_prop})
        self.reference_part_id = 99
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_with_base_factory(self):
        """Test RelativePropertyFactory initialization."""
        base_factory = BasePropertyFactory()
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertEqual(factory.baseFactory, base_factory)
        self.assertEqual(factory.referenceProperties, self.reference_props)
        self.assertEqual(factory.referencePartID, self.reference_part_id)
        self.assertEqual(factory.measureUnit, '')
        self.assertEqual(factory.measureFilter, base_factory.measureFilter)

    def test_initialization_with_custom_unit(self):
        """Test RelativePropertyFactory initialization with custom unit."""
        base_factory = BasePropertyFactory()
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id,
            measureUnit='fold'
        )

        self.assertEqual(factory.measureUnit, 'fold')

    def test_inherits_from_base_factory(self):
        """
        Test that RelativePropertyFactory inherits from BasePropertyFactory.
        """
        base_factory = BasePropertyFactory()
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertIsInstance(factory, BasePropertyFactory)

    def test_create_from_measures_basic(self):
        """Test creating relative property from measures."""
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.measure1])

        self.assertIsInstance(result, RelativeProperty)
        self.assertEqual(result.name, 'strength')
        self.assertEqual(result.value.value, 2.0)  # 200 / 100

    def test_create_from_measures_preserves_reference_id(self):
        """Test that reference part ID is set on created property."""
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.measure1])

        self.assertEqual(result.referenceID, self.reference_part_id)

    def test_create_from_measures_with_calibration_id(self):
        """Test that calibration ID is set on created relative property."""
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        base_factory.setCalibrationID(1)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.measure1])

        self.assertEqual(result.calibrationID, 1)

    def test_create_from_measures_with_custom_unit(self):
        """Test that custom unit is applied to created property."""
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id,
            measureUnit='fold'
        )

        result = factory.createFromMeasures([self.measure1])

        self.assertEqual(str(result.value.unit), 'fold')

    def test_create_from_measures_raises_unmatched_reference(self):
        """Test that unmatched reference raises exception."""
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        different_ref = BaseProperty('other', BaseMeasure('other', 50))
        factory = RelativePropertyFactory(
            base_factory, 
            PropertyList({different_ref}), 
            self.reference_part_id
        )

        with self.assertRaises(ReferencePropertyUnmatchedException):
            factory.createFromMeasures([self.measure1])

    def test_create_from_measures_raises_zero_reference(self):
        """Test that zero reference value raises exception."""
        zero_ref = BaseProperty('strength', BaseMeasure('strength', 0))
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            PropertyList({zero_ref}), 
            self.reference_part_id
        )

        with self.assertRaises(PropertyValueInvalidException):
            factory.createFromMeasures([self.measure1])

    def test_update_from_measures_basic(self):
        """Test updating relative property with new measures."""
        existing_prop = RelativeProperty(
            'strength', 
            BaseMeasure('strength', 2.0, ''),
            referenceID=99
        )
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.updateFromMeasures(existing_prop, [self.measure2])
        
        # Full weight to new data (400/100)
        self.assertEqual(result.value.value, 4.0)  

    def test_update_from_measures_with_weight(self):
        """Test updating relative property with custom data weight."""
        existing_prop = RelativeProperty(
            'strength', 
            BaseMeasure('strength', 2.0, ''),
            referenceID=99
        )
        base_factory = BasePropertyFactory(newDataWeight=0.5, 
                                           measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.updateFromMeasures(existing_prop, [self.measure2])

        self.assertEqual(result.value.value, 3.0)  # (2*0.5 + 4*0.5)

    def test_update_from_measures_empty_list(self):
        """Test updating relative property with empty measure list."""
        existing_prop = RelativeProperty(
            'strength', 
            BaseMeasure('strength', 2.0, ''),
            referenceID=99
        )
        base_factory = BasePropertyFactory(measureFilter=self.noFilter)
        factory = RelativePropertyFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.updateFromMeasures(existing_prop, [])

        self.assertEqual(result.value.value, 2.0)  # No change


if __name__ == '__main__':
    unittest.main()
