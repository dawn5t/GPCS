#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 10:28:16 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.statistics.Function import Mean
from infrastructure.statistics.Filter import BaseStatisticalFilter, CvFilter
from model.part.DerivedPropertyFactory import \
    BaseStrengthFactory, RelativeStrengthFactory, \
    RelativePromoterStrengthFactory, RelativeRbsStrengthFactory, \
    RelativeTerminatorStrengthFactory
from model.part.DerivedPropertyMapper import StrengthMapper
from model.part.Property import BaseProperty, RelativeProperty
from model.part.PropertyCollection import PropertyList
from model.part.PropertyFactory import RelativePropertyFactory
from model.quantity.Measure import BaseMeasure
from model.part.PropertyException import PropertyNormalizationInvalidException


class TestBaseStrengthFactory(unittest.TestCase):
    """
    The test cases for BaseStrengthFactory.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.strength_measure = BaseMeasure('strength', 100, 'RFU')
        self.normalizing_measure = BaseMeasure('concentration', 50, 'RFU')
        self.background_measure = BaseMeasure('strength', 10, 'RFU')
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_with_defaults(self):
        """Test factory initialization with default parameters."""
        factory = BaseStrengthFactory()

        self.assertIsNotNone(factory.mapper)
        self.assertIsNotNone(factory.statistic)
        self.assertEqual(factory.newDataWeight, 1.0)
        self.assertIsNone(factory.calibrationID)
        self.assertIsInstance(factory.measureFilter, CvFilter)

    def test_initialization_with_custom_mapper(self):
        """Test factory initialization with custom mapper."""
        custom_mapper = StrengthMapper()
        factory = BaseStrengthFactory(mapper=custom_mapper)

        self.assertEqual(factory.mapper, custom_mapper)

    def test_initialization_with_custom_statistic(self):
        """Test factory initialization with custom statistic."""
        custom_statistic = Mean()
        factory = BaseStrengthFactory(statistic=custom_statistic)

        self.assertIsNotNone(factory.statistic)

    def test_initialization_with_data_weight(self):
        """Test factory initialization with custom data weight."""
        factory = BaseStrengthFactory(newDataWeight=0.5)

        self.assertEqual(factory.newDataWeight, 0.5)

    def test_set_calibration_id(self):
        """Test setting calibration ID on factory."""
        factory = BaseStrengthFactory()
        factory.setCalibrationID(1)

        self.assertEqual(factory.calibrationID, 1)

    def test_create_from_measures_basic(self):
        """Test creating strength from measures without normalization."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        measures = [self.strength_measure]

        result = factory.createFromMeasures(measures)

        self.assertIsInstance(result, BaseProperty)
        self.assertEqual(result.value.value, 100.0)

    def test_create_from_measures_with_background(self):
        """Test creating strength with background subtraction."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        measures = [self.strength_measure]
        backgrounds = [self.background_measure]

        result = factory.createFromMeasures(measures, backgrounds)

        self.assertEqual(result.value.value, 90.0)  # 100 - 10

    def test_create_from_measures_with_normalization(self):
        """Test creating strength with normalization."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        measures = [self.strength_measure, self.normalizing_measure]

        result = factory.createFromMeasures(measures)

        self.assertEqual(result.value.value, 2.0)  # 100 / 50
        self.assertEqual(str(result.value.unit), '')  # Same units cancel out

    def test_create_from_measures_with_different_units(self):
        """Test creating strength with different units cancels."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        measures = [
            BaseMeasure('strength', 100, 'RFU'),
            BaseMeasure('concentration', 50, 'cell')
        ]

        result = factory.createFromMeasures(measures)

        self.assertEqual(str(result.value.unit), 'RFU/cell')

    def test_create_from_measures_with_calibration_id(self):
        """Test that calibration ID is set on created property."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory.setCalibrationID(1)

        result = factory.createFromMeasures([self.strength_measure])

        self.assertEqual(result.calibrationID, 1)

    def test_create_from_measures_raises_invalid_normalization(self):
        """Test that zero normalizing factor raises exception."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        measures = [
            BaseMeasure('strength', 100, 'RFU'),
            BaseMeasure('concentration', 0, 'RFU')
        ]

        with self.assertRaises(PropertyNormalizationInvalidException):
            factory.createFromMeasures(measures)

    def test_update_from_measures_basic(self):
        """Test updating strength property with new measures."""
        factory = BaseStrengthFactory(measureFilter=self.noFilter)
        existing_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100.0, 'RFU')
        )

        result = factory.updateFromMeasures(existing_prop, 
                                            [self.strength_measure])

        self.assertEqual(result.value.value, 100.0)

    def test_update_from_measures_with_weight(self):
        """Test updating strength property with custom data weight."""
        factory = BaseStrengthFactory(newDataWeight=0.5, measureFilter=self.noFilter)
        existing_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100.0, '')
        )

        result = factory.updateFromMeasures(existing_prop, 
                                            [BaseMeasure('strength', 200)])

        self.assertEqual(result.value.value, 150.0)  # (100*0.5 + 200*0.5)


class TestRelativeStrengthFactory(unittest.TestCase):
    """Unit tests for RelativeStrengthFactory class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.strength_measure = BaseMeasure('strength', 200, 'RFU')
        self.reference_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100.0, '')
        )
        self.reference_props = PropertyList({self.reference_prop})
        self.reference_part_id = 99
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_with_base_factory(self):
        """Test RelativeStrengthFactory initialization."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertEqual(factory.baseFactory, base_factory)
        self.assertEqual(factory.referenceProperties, self.reference_props)
        self.assertEqual(factory.referencePartID, self.reference_part_id)
        self.assertEqual(factory.measureUnit, '')

    def test_initialization_with_custom_unit(self):
        """Test RelativeStrengthFactory initialization with custom unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id,
            measureUnit='custom_unit'
        )

        self.assertEqual(factory.measureUnit, 'custom_unit')

    def test_inherits_from_relative_property_factory(self):
        """
        Test that RelativeStrengthFactory inherits from RelativePropertyFactory
        """
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertIsInstance(factory, RelativePropertyFactory)

    def test_create_from_measures_basic(self):
        """Test creating relative strength from measures."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.strength_measure])

        self.assertIsInstance(result, RelativeProperty)
        self.assertEqual(result.value.value, 2.0)  # 200 / 100

    def test_create_from_measures_preserves_reference_id(self):
        """Test that reference part ID is set on created property."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.strength_measure])

        self.assertEqual(result.referenceID, self.reference_part_id)

    def test_create_from_measures_with_custom_unit(self):
        """Test that custom unit is applied to created property."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id,
            measureUnit='fold'
        )

        result = factory.createFromMeasures([self.strength_measure])

        self.assertEqual(str(result.value.unit), 'fold')

    def test_update_from_measures_basic(self):
        """Test updating relative strength property."""
        existing_prop = RelativeProperty(
            'strength', 
            BaseMeasure('strength', 2.0, ''),
            referenceID=99
        )
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.updateFromMeasures(existing_prop, 
                                            [BaseMeasure('strength', 400)])

        self.assertEqual(result.value.value, 4.0)  # 400 / 100


class TestRelativePromoterStrengthFactory(unittest.TestCase):
    """Unit tests for RelativePromoterStrengthFactory class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.strength_measure = BaseMeasure('strength', 200, 'RFU')
        self.reference_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100.0, '')
        )
        self.reference_props = PropertyList({self.reference_prop})
        self.reference_part_id = 99
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_sets_rpu_unit(self):
        """Test that RelativePromoterStrengthFactory sets RPU unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativePromoterStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertEqual(factory.measureUnit, 'RPU')

    def test_create_from_measures_has_rpu_unit(self):
        """Test that created property has RPU unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativePromoterStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.strength_measure])

        self.assertEqual(str(result.value.unit), 'RPU')


class TestRelativeRbsStrengthFactory(unittest.TestCase):
    """
    The test cases for RelativeRbsStrengthFactory.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.strength_measure = BaseMeasure('strength', 200, 'RFU')
        self.reference_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100.0, '')
        )
        self.reference_props = PropertyList({self.reference_prop})
        self.reference_part_id = 99
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_sets_rru_unit(self):
        """Test that RelativeRbsStrengthFactory sets RRU unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeRbsStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertEqual(factory.measureUnit, 'RRU')

    def test_create_from_measures_has_rru_unit(self):
        """Test that created property has RRU unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeRbsStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.strength_measure])

        self.assertEqual(str(result.value.unit), 'RRU')


class TestRelativeTerminatorStrengthFactory(unittest.TestCase):
    """Unit tests for RelativeTerminatorStrengthFactory class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.strength_measure = BaseMeasure('strength', 200, 'RFU')
        self.reference_prop = BaseProperty(
            'strength', 
            BaseMeasure('strength', 100.0, '')
        )
        self.reference_props = PropertyList({self.reference_prop})
        self.reference_part_id = 99
        self.noFilter = BaseStatisticalFilter()

    def test_initialization_sets_rts_unit(self):
        """Test that RelativeTerminatorStrengthFactory sets RTS unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeTerminatorStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        self.assertEqual(factory.measureUnit, 'RTS')

    def test_create_from_measures_has_rts_unit(self):
        """Test that created property has RTS unit."""
        base_factory = BaseStrengthFactory(measureFilter=self.noFilter)
        factory = RelativeTerminatorStrengthFactory(
            base_factory, 
            self.reference_props, 
            self.reference_part_id
        )

        result = factory.createFromMeasures([self.strength_measure])

        self.assertEqual(str(result.value.unit), 'RTS')


if __name__ == '__main__':
    unittest.main()
