#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 18:34:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
import os
import tempfile
from infrastructure.file.Metafile import BaseMetafile


class TestBaseMetafile(unittest.TestCase):
    """
    The test cases for BaseMetafile.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/Meta/meta.txt'
        self.tempFile = tempfile.mktemp(suffix = '.txt')
    
    def tearDown(self) -> None:
        if os.path.exists(self.tempFile):
            os.remove(self.tempFile)
    
    # Tests for serialize method
    def test_serialize_string_basic(self):
        """Test serializing a basic string."""
        result = BaseMetafile.serialize('hello')
        self.assertEqual(result, 'hello')
    
    def test_serialize_string_with_special_chars(self):
        """Test serializing string with backslash and quotes."""
        result = BaseMetafile.serialize("it's \\test\\")
        self.assertEqual(result, "it\\'s \\\\test\\\\")
    
    # Tests for serializeArray method
    def test_serializeArray_integers(self):
        """Test serializing an array of integers."""
        values = [1, 2, 3]
        result = BaseMetafile.serializeArray(values)
        self.assertEqual(result, '[1,2,3]')
    
    def test_serializeArray_strings(self):
        """Test serializing an array of strings."""
        values = ['a', 'b', 'c']
        result = BaseMetafile.serializeArray(values)
        self.assertEqual(result, "['a','b','c']")
    
    def test_serializeArray_mixed_types(self):
        """Test serializing an array with mixed types."""
        values = [1, 2.5, 'test']
        result = BaseMetafile.serializeArray(values)
        self.assertEqual(result, '[1,2.5,\'test\']')
    
    def test_serializeArray_empty(self):
        """Test serializing an empty array."""
        result = BaseMetafile.serializeArray([])
        self.assertEqual(result, '[]')
    
    # Tests for unserialize method
    def test_unserialize_string_basic(self):
        """Test unserializing a basic string."""
        result = BaseMetafile.unserialize('hello')
        self.assertEqual(result, 'hello')
    
    def test_unserialize_integer(self):
        """Test that integers stay as strings (not converted)."""
        result = BaseMetafile.unserialize('42')
        self.assertEqual(result, '42')
    
    # Tests for unserializeArray method
    def test_unserializeArray_integers(self):
        """Test unserializing an array of integers."""
        value = '[1, 2, 3]'
        result = BaseMetafile.unserializeArray(value)
        self.assertEqual(result, [1, 2, 3])
    
    def test_unserializeArray_strings(self):
        """Test unserializing an array of strings."""
        value = "['value1', 'value2']"
        result = BaseMetafile.unserializeArray(value)
        self.assertEqual(result, ['value1', 'value2'])
    
    def test_unserializeArray_floats(self):
        """Test unserializing an array of floats."""
        value = '[1.0, 2.5, 3.14]'
        result = BaseMetafile.unserializeArray(value)
        self.assertEqual(result, [1.0, 2.5, 3.14])
    
    def test_unserializeArray_mixed(self):
        """Test unserializing array with mixed types."""
        value = "[1, 2.5, 'test']"
        result = BaseMetafile.unserializeArray(value)
        self.assertEqual(result, [1, 2.5, 'test'])
    
    def test_unserializeArray_not_array(self):
        """Test unserializing non-array string."""
        value = 'not an array'
        result = BaseMetafile.unserializeArray(value)
        self.assertEqual(result, [])
    
    # Tests for get method
    def test_get_all_properties(self):
        """Test getting all properties from sample file."""
        meta_file = BaseMetafile(self.sampleFile)
        names = ['property1', 'property2', 'property3', 'property4', 'property5']
        result = meta_file.get(names)
        
        self.assertEqual(len(result), 5)
    
    def test_get_string_value(self):
        """Test getting string values."""
        meta_file = BaseMetafile(self.sampleFile)
        result = meta_file.get(['property1'])
        
        self.assertIn('property1', result)
        self.assertEqual(result['property1'], 'value1')
    
    def test_get_integer_value(self):
        """Test getting integer value."""
        meta_file = BaseMetafile(self.sampleFile)
        result = meta_file.get(['property3'])
        
        self.assertIn('property3', result)
        self.assertEqual(result['property3'], '1.0')  # Strings stay as strings
    
    def test_get_integer_array(self):
        """Test getting integer array."""
        meta_file = BaseMetafile(self.sampleFile)
        result = meta_file.get(['property4'])
        
        self.assertIn('property4', result)
        self.assertEqual(result['property4'], [1, 2, 3, 4, 5])
    
    def test_get_string_array(self):
        """Test getting string array."""
        meta_file = BaseMetafile(self.sampleFile)
        result = meta_file.get(['property5'])
        
        self.assertIn('property5', result)
        self.assertEqual(result['property5'], ['value1', 'value2'])
    
    def test_get_nonexistent_property(self):
        """Test getting a non-existent property."""
        meta_file = BaseMetafile(self.sampleFile)
        result = meta_file.get(['nonexistent'])
        
        self.assertEqual(len(result), 0)
    
    def test_get_nonexistent_file(self):
        """Test getting from a non-existent file."""
        meta_file = BaseMetafile('nonexistent.txt')
        result = meta_file.get(['property1'])
        
        self.assertEqual(len(result), 0)
    
    def test_get_multiple_properties(self):
        """Test getting multiple properties at once."""
        meta_file = BaseMetafile(self.sampleFile)
        result = meta_file.get(['property1', 'property3', 'property4'])
        
        self.assertEqual(len(result), 3)
        self.assertIn('property1', result)
        self.assertIn('property3', result)
        self.assertIn('property4', result)
    
    # Tests for put method (write operations)
    def test_put_simple_properties(self):
        """Test writing simple properties to file."""
        meta_file = BaseMetafile(self.tempFile)
        values = {
            'name': 'test',
            'number': 42,
            'ratio': 3.14
        }
        meta_file.put(values)
        
        # Verify by reading back
        result = meta_file.get(['name', 'number', 'ratio'])
        self.assertEqual(result['name'], 'test')
        self.assertEqual(result['number'], '42')
    
    def test_put_with_arrays(self):
        """Test writing properties with arrays."""
        meta_file = BaseMetafile(self.tempFile)
        values = {
            'numbers': [1, 2, 3],
            'words': ['a', 'b', 'c']
        }
        meta_file.put(values)
        
        # Verify by reading back
        result = meta_file.get(['numbers', 'words'])
        self.assertEqual(result['numbers'], [1, 2, 3])
        self.assertEqual(result['words'], ['a', 'b', 'c'])
    
    def test_put_overwrites_file(self):
        """Test that put overwrites previous content."""
        meta_file = BaseMetafile(self.tempFile)
        
        # Write first set of values
        meta_file.put({'old_prop': 'old_value'})
        
        # Write new set of values
        meta_file.put({'new_prop': 'new_value'})
        
        # Verify only new properties exist
        result = meta_file.get(['old_prop', 'new_prop'])
        self.assertNotIn('old_prop', result)
        self.assertIn('new_prop', result)


if __name__ == '__main__':
    unittest.main()
