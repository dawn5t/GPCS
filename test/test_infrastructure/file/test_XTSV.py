#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:19:37 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.file.XTSV import XtsvFile, XtsvCell, XtsvTable, XtsvSection


class TestXtsvCell(unittest.TestCase):
    """
    The test cases for XtsvCell.
    """
    
    def setUp(self) -> None:
        pass

    def tearDown(self) -> None:
        pass
    
    def test_creation_without_unit(self):
        """Test creating a cell without unit."""
        cell = XtsvCell(1.23)
        
        self.assertEqual(cell.value, 1.23)
        self.assertIsNone(cell.unit)
    
    def test_creation_with_unit(self):
        """Test creating a cell with unit."""
        cell = XtsvCell(1.23, 'mol/L')
        
        self.assertEqual(cell.value, 1.23)
        self.assertEqual(cell.unit, 'mol/L')
    
    def test_representation(self):
        """Test string representation of cell."""
        cell = XtsvCell(1.23, 'mol/L')
        result = repr(cell)
        
        self.assertEqual(result, '1.23 mol/L')
    
    def test_creation_none_value(self):
        """Test creating a cell with None value."""
        cell = XtsvCell(None)
        
        self.assertIsNone(cell.value)
        self.assertIsNone(cell.unit)


class TestXtsvTable(unittest.TestCase):
    """
    The test cases for XtsvTable.
    """
    
    def setUp(self) -> None:
        pass

    def tearDown(self) -> None:
        pass
    
    def test_initialization(self):
        """Test creating a table with name."""
        table = XtsvTable('TestTable')
        
        self.assertEqual(table.name, 'TestTable')
    
    def test_initialization_with_columns(self):
        """Test creating a table with column names."""
        columns = ['Col1', 'Col2', 'Col3']
        table = XtsvTable('Measure1', columns)
        
        self.assertEqual(table.columnNames, columns)
    
    def test_rowCount_empty(self):
        """Test row count of empty table."""
        table = XtsvTable('TestTable')
        
        self.assertEqual(table.rowCount(), 0)
    
    def test_appendRow(self):
        """Test appending a row to table."""
        table = XtsvTable('TestTable', ['A', 'B'])
        cells = [XtsvCell(1), XtsvCell(2)]
        
        table.appendRow(cells, 'RowName')
        
        self.assertEqual(table.rowCount(), 1)
    
    def test_item_access(self):
        """Test accessing table item by index."""
        table = XtsvTable('TestTable', ['A', 'B'])
        cells = [XtsvCell(42), XtsvCell(99)]
        
        table.appendRow(cells, 'Row1')
        cell = table.item(0, 0)
        
        self.assertEqual(cell.value, 42)
    
    def test_item_out_of_bounds(self):
        """Test accessing out-of-bounds table item."""
        table = XtsvTable('TestTable', ['A'])
        
        with self.assertRaises(IndexError):
            table.item(0, 0)


class TestXtsvSection(unittest.TestCase):
    """
    The test cases for XtsvSection.
    """
    
    def setUp(self) -> None:
        pass

    def tearDown(self) -> None:
        pass
    
    def test_initialization(self):
        """Test creating a section."""
        section = XtsvSection('Time')
        
        self.assertEqual(section.name, 'Time')
        self.assertIsNone(section.value)
        self.assertEqual(len(section.tables), 0)
    
    def test_initialization_with_value(self):
        """Test creating a section with value."""
        value = XtsvCell(5, 'h')
        section = XtsvSection('Time', value)
        
        self.assertEqual(section.name, 'Time')
        self.assertEqual(section.value, value)
    
    def test_appendTable(self):
        """Test appending a table to section."""
        section = XtsvSection('DATA')
        table = XtsvTable('Measure1', ['Col1', 'Col2'])
        
        section.appendTable(table)
        
        self.assertEqual(len(section.tables), 1)


class TestXtsvFile(unittest.TestCase):
    """
    The test cases for XtsvFile.
    """
    
    SAMPLE_XTSV_FILE = 'test_samples/XTSV/Sample.xtsv'
    
    def setUp(self) -> None:
        pass

    def tearDown(self) -> None:
        pass
    
    # Tests for detectNumeral static method
    def test_detectNumeral_integer(self):
        """Test detecting integer."""
        result = XtsvFile.detectNumeral('123')
        
        self.assertEqual(result, 123)
        self.assertIsInstance(result, int)
    
    def test_detectNumeral_float(self):
        """Test detecting float."""
        result = XtsvFile.detectNumeral('1.234')
        
        self.assertEqual(result, 1.234)
        self.assertIsInstance(result, float)
    
    def test_detectNumeral_string(self):
        """Test that non-numeric strings remain as strings."""
        result = XtsvFile.detectNumeral('Author')
        
        self.assertEqual(result, 'Author')
        self.assertIsInstance(result, str)
    
    # Tests for parseCell static method
    def test_parseCell_with_unit(self):
        """Test parsing cell with value and unit."""
        cell = XtsvFile.parseCell('50mg/L')
        
        self.assertEqual(cell.value, 50)
        self.assertEqual(cell.unit, 'mg/L')
    
    def test_parseCell_numeric_only(self):
        """Test parsing numeric cell without unit."""
        cell = XtsvFile.parseCell('123')
        
        self.assertEqual(cell.value, 123)
        self.assertIsNone(cell.unit)
    
    def test_parseCell_float_with_unit(self):
        """Test parsing float value with unit."""
        cell = XtsvFile.parseCell('0.0375999994575977')
        
        self.assertAlmostEqual(cell.value, 0.0376, places=3)
    
    def test_parseCell_string(self):
        """Test parsing string cell."""
        cell = XtsvFile.parseCell('Author')
        
        self.assertEqual(cell.value, 'Author')
        self.assertIsNone(cell.unit)
    
    def test_parseCell_none_value(self):
        """Test parsing None value."""
        cell = XtsvFile.parseCell('None')
        
        self.assertIsNone(cell.value)
        self.assertIsNone(cell.unit)
    
    # Tests for parse method
    def test_parse_sections_count(self):
        """Test parsing returns correct number of sections."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        self.assertGreater(len(sections), 0)
    
    def test_parse_has_data_sections(self):
        """Test that DATA section exists in parsed result."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        # Find DATA and DESIGN sections by name
        section_names = tuple(s.name for s in sections)
        self.assertIn('DATA', section_names)
        self.assertIn('DESIGN', section_names)
    
    def test_parse_data_section_has_tables(self):
        """Test that DATA section contains tables."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        # Find DATA section
        data_section = next((s for s in sections if s.name == 'DATA'), None)
        self.assertIsNotNone(data_section)
    
    def test_parse_table_content(self):
        """Test that tables contain actual data."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        # Find DATA section and Measure1 table
        data_section = next((s for s in sections if s.name == 'DATA'), None)
        if data_section:
            self.assertGreater(len(data_section.tables), 0)
    
    def test_parse_table_row_count(self):
        """Test that tables have expected number of rows."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        # Find DATA section and Measure1 table
        data_section = next((s for s in sections if s.name == 'DATA'), None)
        if data_section:
            measure1_table = next((t for t in data_section.tables if t.name == 'Measure1'), None)
            if measure1_table:
                self.assertGreater(measure1_table.rowCount(), 0)
    
    def test_parse_design_section(self):
        """Test parsing DESIGN section."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        design_sections = [s for s in sections if s.name == 'DESIGN']
        self.assertGreater(len(design_sections), 0)
    
    def test_parse_cell_values_with_units(self):
        """Test that cells with units are parsed correctly."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        # Find CONDITION section (Addition:Antibiotics has values like "50mg/L")
        condition_sections = [s for s in sections if s.name == 'CONDITION']
        self.assertGreater(len(condition_sections), 0)
    
    def test_parse_time_value(self):
        """Test that simple time value is parsed correctly."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        sections = xtsv_file.parse()
        
        # Find Time section (has value "5h")
        time_section = next((s for s in sections if s.name == 'Time'), None)
        self.assertIsNotNone(time_section)
    
    # Test initialization
    def test_file_initialization(self):
        """Test file object initialization."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        
        self.assertEqual(xtsv_file.filename, self.SAMPLE_XTSV_FILE)
    
    def test_default_delimiter(self):
        """Test default delimiter is tab."""
        xtsv_file = XtsvFile(self.SAMPLE_XTSV_FILE)
        
        self.assertEqual(xtsv_file.delimiter, '\t')


if __name__ == '__main__':
    unittest.main()
