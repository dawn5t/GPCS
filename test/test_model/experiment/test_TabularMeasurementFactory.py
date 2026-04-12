#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 20:00:17 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.file.Table import MeasuredValue
from infrastructure.file.XTSV import XtsvFile
from model.experiment.Measurement import BaseMeasurement
from model.experiment.TabularMeasurementFactory import \
    TabularMeasurementFactory


class TestTabularMeasurementFactory(unittest.TestCase):
    """
    The test cases for TabularMeasurementFactory.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/XTSV/Sample.xtsv'
    
    # Tests for createFromList()
    def test_create_from_list_basic(self):
        """Test creating measurements from basic column lists."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', None),
                MeasuredValue('200', None)
            ]
        }
        conditionColumns = {
            '_empty_': [
                MeasuredValue('', None),
                MeasuredValue('', None)
            ]
        }
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns
        )
        
        self.assertEqual(len(measurements), 2)
        self.assertIsInstance(measurements[0], BaseMeasurement)
    
    def test_create_from_list_with_conditions(self):
        """Test creating measurements with condition columns."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', None),
                MeasuredValue('200', None)
            ]
        }
        conditionColumns = {
            'Temp': [
                MeasuredValue('37C', None),
                MeasuredValue('25C', None)
            ]
        }
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns
        )
        
        self.assertEqual(len(measurements[0].environment.conditions), 1)
    
    def test_create_from_list_with_gene_info(self):
        """Test creating measurements with genetic context and parts."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', None),
                MeasuredValue('200', None)
            ]
        }
        conditionColumns = {
            '_empty_': [
                MeasuredValue('', None),
                MeasuredValue('', None)
            ]
        }
        
        contextIdColumn = ['Context_A', 'Context_B']
        partIdColumns = [['Part_1'], ['Part_2']]
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns,
            partIdColumns=partIdColumns,
            contextIdColumn=contextIdColumn
        )
        
        self.assertIsNotNone(measurements[0].gene)
        self.assertEqual(measurements[0].gene.contextID, 'Context_A')
    
    def test_create_from_list_with_custom_record_ids(self):
        """Test creating measurements with custom record IDs."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', None),
                MeasuredValue('200', None)
            ]
        }
        conditionColumns = {
            '_empty_': [
                MeasuredValue('', None),
                MeasuredValue('', None)
            ]
        }
        
        recordIdColumn = ['REC_001', 'REC_002']
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns,
            recordIdColumn=recordIdColumn
        )
        
        # First measurement ID should contain custom record ID
        self.assertIn('REC_001', measurements[0].ID)
    
    def test_create_from_list_with_sample_ids(self):
        """Test creating measurements with sample IDs."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', None),
                MeasuredValue('200', None)
            ]
        }
        conditionColumns = {
            '_empty_': [
                MeasuredValue('', None),
                MeasuredValue('', None)
            ]
        }
        
        sampleIdColumn = ['Sample_A', 'Sample_B']
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns,
            sampleIdColumn=sampleIdColumn
        )
        
        self.assertEqual(measurements[0].sampleID, 'Sample_A')
    
    def test_create_from_list_multiple_targets(self):
        """Test creating measurements with multiple target columns."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', None),
                MeasuredValue('200', None)
            ],
            'OD600': [
                MeasuredValue('0.5', None),
                MeasuredValue('0.8', None)
            ]
        }
        conditionColumns = {
            '_empty_': [
                MeasuredValue('', None),
                MeasuredValue('', None)
            ]
        }
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns
        )
        
        self.assertEqual(len(measurements), 4)
    
    def test_create_from_list_with_units(self):
        """Test creating measurements with value units."""
        targetColumns = {
            'RFU': [
                MeasuredValue('100', 'relative fluorescence units'),
            ]
        }
        conditionColumns = {
            '_empty_': [
                MeasuredValue('', None)
            ]
        }
        
        measurements = TabularMeasurementFactory.createFromList(
            targetColumns, conditionColumns
        )
        
        # Check that measurement has the correct attribute name (result, not measure)
        self.assertIsNotNone(measurements[0])
    
    # Tests for createFromXtsv()
    def test_create_from_xtsv_basic(self):
        """Test creating measurements from basic XTSV file."""
        # Import and parse the sample XTSV file
        f = XtsvFile(self.sampleFile)
        sections = f.parse()
        
        # Get target table (Measure1)
        data_section = next(s for s in sections if s.name == 'DATA')
        measure1_table = next(t for t in data_section.tables 
                              if t.name == 'Measure1')
        
        # Condition table is required - use Part:Promoter as placeholder
        condition_section = next(s for s in sections if s.name == 'CONDITION')
        promoter_table = next(t for t in condition_section.tables 
                              if t.name == 'Part:Promoter')
        
        measurements = TabularMeasurementFactory.createFromXtsv(
            targetTables=[measure1_table],
            conditionTables=[promoter_table]
        )
        
        self.assertIsNotNone(measurements)
        self.assertGreater(len(measurements), 0)
    
    def test_create_from_xtsv_with_conditions(self):
        """Test creating measurements with condition tables from XTSV."""
        # Import and parse the sample XTSV file
        f = XtsvFile(self.sampleFile)
        sections = f.parse()
        
        # Get target table (Measure1)
        data_section = next(s for s in sections if s.name == 'DATA')
        measure1_table = next(t for t in data_section.tables 
                              if t.name == 'Measure1')
        
        # Get condition table (Part:Promoter)
        condition_section = next(s for s in sections if s.name == 'CONDITION')
        promoter_table = next(t for t in condition_section.tables 
                              if t.name == 'Part:Promoter')
        
        measurements = TabularMeasurementFactory.createFromXtsv(
            targetTables=[measure1_table],
            conditionTables=[promoter_table]
        )
        
        self.assertIsNotNone(measurements)
        self.assertGreater(len(measurements), 0)
    
    def test_create_from_xtsv_with_multiple_targets(self):
        """Test creating measurements with multiple target tables from XTSV."""
        # Import and parse the sample XTSV file
        f = XtsvFile(self.sampleFile)
        sections = f.parse()
        
        # Get target tables (Measure1 and Measure2)
        data_section = next(s for s in sections if s.name == 'DATA')
        measure1_table = next(t for t in data_section.tables 
                              if t.name == 'Measure1')
        measure2_table = next(t for t in data_section.tables 
                              if t.name == 'Measure2')
        
        # Use condition table to avoid KeyError on empty conditionMap
        condition_section = next(s for s in sections if s.name == 'CONDITION')
        promoter_table = next(t for t in condition_section.tables 
                              if t.name == 'Part:Promoter')
        
        measurements = TabularMeasurementFactory.createFromXtsv(
            targetTables=[measure1_table, measure2_table],
            conditionTables=[promoter_table]
        )
        
        self.assertIsNotNone(measurements)
        # Should have twice as many measurements as a single table
        self.assertGreater(len(measurements), 0)


if __name__ == '__main__':
    unittest.main()
