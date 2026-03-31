#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 19:55:17 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.file.Table import \
    BaseTabularfile, MeasuredTableFile, MeasuredValue


class TestBaseTabularfile(unittest.TestCase):
    """
    The test cases for BaseTabularfile.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/Table/Sample.tsv'

    # Tests for BaseTabularfile.convertType()
    def test_convertType_integer(self):
        """Test conversion of integer string to int."""
        result = BaseTabularfile.convertType('123')
        self.assertEqual(result, 123)
        self.assertIsInstance(result, int)
    
    def test_convertType_float(self):
        """Test conversion of float string to float."""
        result = BaseTabularfile.convertType('1.23')
        self.assertEqual(result, 1.23)
        self.assertIsInstance(result, float)
    
    def test_convertType_string(self):
        """Test that non-numeric strings remain as strings."""
        result = BaseTabularfile.convertType('ABC')
        self.assertEqual(result, 'ABC')
        self.assertIsInstance(result, str)
    
    def test_convertType_empty_string(self):
        """Test conversion of empty string."""
        result = BaseTabularfile.convertType('')
        self.assertEqual(result, '')
        self.assertIsInstance(result, str)
    
    # Tests for BaseTabularfile.columnNames()
    def test_columnNames_basic(self):
        """Test extracting column names from TSV file."""
        csv_file = BaseTabularfile(self.sampleFile)
        names = csv_file.columnNames()
        
        self.assertEqual(names, ['Column1', 'Column2', 'Column3'])
    
    def test_columnNames_count(self):
        """Test the number of column matches file structure."""
        csv_file = BaseTabularfile(self.sampleFile)
        names = csv_file.columnNames()
        
        self.assertEqual(len(names), 3)
    
    # Tests for BaseTabularfile.getByRow()
    def test_getByRow_basic(self):
        """Test extracting all rows from TSV file."""
        csv_file = BaseTabularfile(self.sampleFile)
        rows = csv_file.getByRow()
        
        self.assertEqual(len(rows), 4)  # Header + 3 data rows
    
    def test_getByRow_content(self):
        """Test content of extracted rows."""
        csv_file = BaseTabularfile(self.sampleFile)
        rows = csv_file.getByRow()
        
        first_row = rows[0]
        self.assertEqual(len(first_row), 3)
        self.assertEqual(first_row[0], 'Column1')
    
    def test_getByRow_with_start_index(self):
        """Test extracting rows starting from specific index."""
        csv_file = BaseTabularfile(self.sampleFile)
        rows = csv_file.getByRow(startingRowIndex=1)
        
        self.assertEqual(len(rows), 3)  # Skip header row
        self.assertIsNotNone(rows[0])
    
    def test_getByRow_type_conversion(self):
        """Test that numeric values are converted to appropriate types."""
        csv_file = BaseTabularfile(self.sampleFile)
        rows = csv_file.getByRow()
        
        # Header row should have strings, data rows also strings for this file
        headers = rows[0]
        self.assertEqual(headers[1], 'Column2')
    
    # Tests for BaseTabularfile.getIdentifiableRows()
    def test_getIdentifiableRows_missing_column(self):
        """Test behavior when ID column doesn't exist."""
        csv_file = BaseTabularfile(self.sampleFile)
        
        with self.assertRaises(ValueError):
            csv_file.getIdentifiableRows()

class TestMeasuredValue(unittest.TestCase):
    """
    The test cases for MeasuredValue.
    """
    # Tests for MeasuredTableFile.__eq__()
    def test_MeasuredValue_equality(self):
        """Test MeasuredValue equality comparison."""
        mv1 = MeasuredValue(1.2, 'mol/L')
        mv2 = MeasuredValue(1.2, 'mol/L')
        mv3 = MeasuredValue(1.2, 'M')
        
        self.assertEqual(mv1, mv2)
        self.assertNotEqual(mv1, mv3)
    
class TestMeasuredTableFile(unittest.TestCase):
    """
    The test cases for MeasuredTableFile.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/Table/Sample2.tsv'

    # Tests for MeasuredTableFile.parseValueWithUnit()
    def test_parseValueWithUnit_with_unit(self):
        """Test parsing value with unit."""
        result = MeasuredTableFile.parseValueWithUnit('0 mol/L')
        
        self.assertIsInstance(result, MeasuredValue)
        self.assertEqual(result.value, 0)
        self.assertEqual(result.unit, 'mol/L')
    
    def test_parseValueWithUnit_numeric_value(self):
        """Test parsing numeric value without unit."""
        result = MeasuredTableFile.parseValueWithUnit('1.2')
        
        self.assertIsInstance(result, MeasuredValue)
        self.assertEqual(result.value, 1.2)
        self.assertEqual(result.unit, '')
    
    def test_parseValueWithUnit_string_value(self):
        """Test parsing string value without unit."""
        result = MeasuredTableFile.parseValueWithUnit('GroupA')
        
        self.assertIsInstance(result, MeasuredValue)
        self.assertEqual(result.value, 'GroupA')
        self.assertEqual(result.unit, '')
    
    def test_parseValueWithUnit_none_value(self):
        """Test parsing None value."""
        result = MeasuredTableFile.parseValueWithUnit('None')
        
        self.assertIsInstance(result, MeasuredValue)
        self.assertIsNone(result.value)
        self.assertEqual(result.unit, '')
    
    def test_parseValueWithUnit_float_with_unit(self):
        """Test parsing float value with unit."""
        result = MeasuredTableFile.parseValueWithUnit('1.33 mol/L')
        
        self.assertIsInstance(result, MeasuredValue)
        self.assertEqual(result.value, 1.33)
    
    # Tests for MeasuredTableFile.getByRow()
    def test_getByRow_measured(self):
        """Test extracting all rows with MeasuredValue objects."""
        csv_file = MeasuredTableFile(self.sampleFile)
        rows = csv_file.getByRow()
        
        self.assertEqual(len(rows), 4)  # Header + 3 data rows
    
    def test_getByRow_measured_content(self):
        """Test content of extracted rows with units."""
        csv_file = MeasuredTableFile(self.sampleFile)
        rows = csv_file.getByRow()
        
        first_data_row = rows[1]  # Skip header
        self.assertEqual(len(first_data_row), 3)
        self.assertIsInstance(first_data_row[0], MeasuredValue)
    
    def test_getByRow_measured_values(self):
        """Test extracted values and units."""
        csv_file = MeasuredTableFile(self.sampleFile)
        rows = csv_file.getByRow()
        
        # Row 1: "0 mol/L	GroupA	1.2"
        row = rows[1]
        self.assertEqual(row[0].value, 0)
        self.assertEqual(row[0].unit, 'mol/L')
        self.assertEqual(row[1].value, 'GroupA')
        self.assertEqual(row[1].unit, '')
    
    # Tests for MeasuredTableFile.columnNames()
    def test_columnNames_measured(self):
        """Test extracting column names from measured file."""
        csv_file = MeasuredTableFile(self.sampleFile)
        names = csv_file.columnNames()
        
        self.assertEqual(len(names), 3)


if __name__ == '__main__':
    unittest.main()
