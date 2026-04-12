#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Apr 12 12:57:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.calibration.Calibrator import BaseCalibrator
from model.calibration.Sampler import PropertySampler
from model.environment.Environment import BaseEnvironment
from model.experiment.Experiment import BaseExperiment
from model.experiment.Gene import BaseGene
from model.experiment.Measurement import BaseMeasurement
from model.part.Functionality import BaseFunctionality
from model.part.Part import BasePart
from model.part.Property import BaseProperty
from model.part.PropertyCollection import ConditionalProperty, PropertyList
from model.part.PropertyFactory import BasePropertyFactory
from model.part.PropertyStatistics import PropertyStatisticalFunction
from model.quantity.Measure import BaseMeasure


class TestBaseCalibrator(unittest.TestCase):
    """
    The test cases for BaseCalibrator.
    """
    # Tests for __init__()
    def test_initialization_with_defaults(self):
        """Test creating calibrator with default parameters."""
        calibrator = BaseCalibrator()

        self.assertIsNotNone(calibrator.measurementMapper)
        self.assertIsInstance(calibrator.measurementMapper, PropertySampler)
        self.assertIsNotNone(calibrator.propertyFactory)
        self.assertIsInstance(calibrator.propertyFactory, BasePropertyFactory)

    def test_initialization_with_custom_mapper(self):
        """Test creating calibrator with custom measurement mapper."""
        custom_mapper = PropertySampler()
        calibrator = BaseCalibrator(measurementMapper=custom_mapper)

        self.assertIs(calibrator.measurementMapper, custom_mapper)
        self.assertIsNotNone(calibrator.propertyFactory)

    def test_initialization_with_custom_factory(self):
        """Test creating calibrator with custom property factory."""
        custom_factory = BasePropertyFactory()
        calibrator = BaseCalibrator(propertyFactory=custom_factory)

        self.assertIs(calibrator.propertyFactory, custom_factory)
        self.assertIsNotNone(calibrator.measurementMapper)

    def test_initialization_with_both_custom(self):
        """Test creating calibrator with both custom mapper and factory."""
        custom_mapper = PropertySampler()
        custom_factory = BasePropertyFactory()
        calibrator = BaseCalibrator(
            measurementMapper=custom_mapper,
            propertyFactory=custom_factory
        )

        self.assertIs(calibrator.measurementMapper, custom_mapper)
        self.assertIs(calibrator.propertyFactory, custom_factory)

    # Tests for filterMeasurementByPart()
    def test_filter_measurement_by_part_empty_experiments(self):
        """Test filtering with no experiments returns empty list."""
        calibrator = BaseCalibrator()
        part = BasePart(ID=10, name='test_part', 
                        functionality=BaseFunctionality())

        result = calibrator.filterMeasurementByPart([], part)

        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_filter_measurement_by_part_no_matching_measurements(self):
        """Test filtering with measurements not matching part ID."""
        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')

        # Create measurement with different part ID
        gene = BaseGene(contextID=1, partIDs=[20, 30])
        measurement = BaseMeasurement('M1', result=measure, gene=gene)

        experiment = BaseExperiment(ID=1, name='Exp1')
        experiment.addRecord(measurement)

        calibrator = BaseCalibrator()
        part = BasePart(ID=10, name='test_part', 
                        functionality=BaseFunctionality())

        result = calibrator.filterMeasurementByPart([experiment], part)

        self.assertEqual(len(result), 0)

    def test_filter_measurement_by_part_matches_part_id(self):
        """
        Test filtering correctly finds measurements with matching part ID.
        """
        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')

        gene = BaseGene(contextID=1, partIDs=[10, 20])
        measurement = BaseMeasurement('M1', result=measure, gene=gene)

        experiment = BaseExperiment(ID=1, name='Exp1')
        experiment.addRecord(measurement)

        calibrator = BaseCalibrator()
        part = BasePart(ID=10, name='test_part', 
                        functionality=BaseFunctionality())

        result = calibrator.filterMeasurementByPart([experiment], part)

        self.assertEqual(len(result), 1)
        # Note: getRecords() returns clones, so compare by ID
        self.assertEqual(result[0].ID, 'M1')

    def test_filter_measurement_by_part_excludes_none_gene(self):
        """Test filtering excludes measurements without gene."""
        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measurement = BaseMeasurement('M1', result=measure)  # No gene

        experiment = BaseExperiment(ID=1, name='Exp1')
        experiment.addRecord(measurement)

        calibrator = BaseCalibrator()
        part = BasePart(ID=10, name='test_part', 
                        functionality=BaseFunctionality())

        result = calibrator.filterMeasurementByPart([experiment], part)

        self.assertEqual(len(result), 0)

    def test_filter_measurement_by_part_multiple_experiments(self):
        """Test filtering across multiple experiments."""
        # Experiment 1 has matching part
        measure1 = BaseMeasure('fluorescence', 100.5, 'a.u.')
        gene1 = BaseGene(contextID=1, partIDs=[10])
        measurement1 = BaseMeasurement('M1', result=measure1, gene=gene1)
        experiment1 = BaseExperiment(ID=1, name='Exp1')
        experiment1.addRecord(measurement1)

        # Experiment 2 has different part
        measure2 = BaseMeasure('absorbance', 0.85, 'OD')
        gene2 = BaseGene(contextID=2, partIDs=[20])
        measurement2 = BaseMeasurement('M2', result=measure2, gene=gene2)
        experiment2 = BaseExperiment(ID=2, name='Exp2')
        experiment2.addRecord(measurement2)

        calibrator = BaseCalibrator()
        part = BasePart(ID=10, name='test_part', 
                        functionality=BaseFunctionality())

        result = calibrator.filterMeasurementByPart([experiment1, experiment2],
                                                    part)

        self.assertEqual(len(result), 1)
        # Note: getRecords() returns clones, so compare by ID
        self.assertEqual(result[0].ID, 'M1')

    # Tests for calibratePropertyCollection()
    def test_calibrate_property_collection_new_environment(self):
        """Test adding new environment to property collection."""
        prop1 = ConditionalProperty('fluorescence', {})  # Empty old collection
        env_measure = BaseMeasure('temperature', '37', '℃')
        env = BaseEnvironment({env_measure})

        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')
        new_prop = BaseProperty('fluorescence', measure)
        prop2 = ConditionalProperty('fluorescence', 
                                    {env: PropertyList({new_prop})})

        calibrator = BaseCalibrator()
        result = calibrator.calibratePropertyCollection(prop1, prop2)

        self.assertEqual(result.name, 'fluorescence')
        self.assertIn(env, result.environments())

    def test_calitate_property_collection_existing_environment(self):
        """Test updating existing environment in property collection."""
        env_measure = BaseMeasure('temperature', '37', '℃')
        env = BaseEnvironment({env_measure})

        # Old collection has property with value 50.0
        old_measure = BaseMeasure('fluorescence', 50.0, 'a.u.')
        old_prop = BaseProperty('fluorescence', old_measure)
        prop1 = ConditionalProperty('fluorescence', 
                                    {env: PropertyList({old_prop})})

        # New collection has property with value 100.0
        new_measure = BaseMeasure('fluorescence', 100.5, 'a.u.')
        new_prop = BaseProperty('fluorescence', new_measure)
        prop2 = ConditionalProperty('fluorescence', 
                                    {env: PropertyList({new_prop})})

        calibrator = BaseCalibrator()
        result = calibrator.calibratePropertyCollection(prop1, prop2)

        self.assertEqual(result.name, 'fluorescence')
        self.assertIn(env, result.environments())

    def test_calibrate_property_collection_multiple_properties(self):
        """Test handling multiple properties in collection."""
        env_measure = BaseMeasure('temperature', '37', '℃')
        env = BaseEnvironment({env_measure})

        measure1 = BaseMeasure('fluorescence', 100.5, 'a.u.')
        measure2 = BaseMeasure('absorbance', 0.85, 'OD')

        prop1 = BaseProperty('fluorescence', measure1)
        prop2 = BaseProperty('absorbance', measure2)

        propCollection = ConditionalProperty('multi',
            {env: PropertyList({prop1, prop2})})

        calibrator = BaseCalibrator()
        result = calibrator.calibratePropertyCollection(
            ConditionalProperty('multi', {}),
            propCollection
        )

        self.assertEqual(len(result.environments()), 1)

    # Tests for createProperties() static method
    def test_create_properties_single_measurement_with_background(self):
        """
        Test creating properties from single measurement with background.
        """
        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')
        bg_measure = BaseMeasure('fluorescence', 10.0, 'a.u.')

        measurement = BaseMeasurement('M1', result=measure, sampleID='S1')
        bg_measurement = BaseMeasurement('BG1', result=bg_measure, 
                                         sampleID='BG')

        mapper = PropertySampler()
        factory = BasePropertyFactory()

        statistic = PropertyStatisticalFunction(factory.statistic)

        result = BaseCalibrator.createProperties(
            [measurement], mapper, factory, statistic, [bg_measurement])

        self.assertIsInstance(result, PropertyList)
        self.assertEqual(len(result), 1)
        prop = next(iter(result))
        self.assertEqual(prop.name, 'fluorescence')

    def test_create_properties_with_background(self):
        """Test creating properties with matching background measures."""
        measure = BaseMeasure('fluorescence', 100.5, 'a.u.')
        bg_measure = BaseMeasure('fluorescence', 10.0, 'a.u.')

        # Group the same measurement to have environment context
        env1 = BaseEnvironment({BaseMeasure('temp', '37', '℃')})
        env2 = BaseEnvironment({BaseMeasure('temp', '25', '℃')})

        measurement1 = BaseMeasurement('M1', result=measure.clone(),
                                       sampleID='S1', environment=env1)
        measurement2 = BaseMeasurement('M2', result=measure.clone(),
                                       sampleID='S2', environment=env2)

        bg_measurement = BaseMeasurement('BG1', result=bg_measure, 
                                         sampleID='BG')

        mapper = PropertySampler()
        factory = BasePropertyFactory()

        statistic = PropertyStatisticalFunction(factory.statistic)

        # Provide matching background measure for subtraction
        result = BaseCalibrator.createProperties(
            [measurement1, measurement2], mapper, factory, statistic,
            [bg_measurement])

        self.assertIsInstance(result, PropertyList)
        self.assertEqual(len(result), 1)
        prop = next(iter(result))
        self.assertEqual(prop.name, 'fluorescence')
        # Value = mean(measures) - mean(background) = 100.5 - 10.0 = 90.5
        self.assertAlmostEqual(prop.value.value, 90.5)


if __name__ == '__main__':
    unittest.main()
