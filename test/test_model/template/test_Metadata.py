#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 19:31:09 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import json
import unittest
from model.template.Metadata import MetadataEntry, MetadataList


class TestMetadataEntry(unittest.TestCase):
    """
    The test cases for MetadataEntry.
    """
    def _create_simple_entry(self) -> MetadataEntry:
        """Helper method to create a simple metadata entry."""
        return MetadataEntry('simple_field')

    def _create_complete_entry(self) -> MetadataEntry:
        """Helper method to create a complete metadata entry."""
        return MetadataEntry(
            name='complete_field',
            mandatory=True,
            defaultValue='default_value'
        )

    # Tests for MetadataEntry.__init__()
    def test_initialization_with_minimum_params(self):
        """Test creating an entry with minimal required parameters."""
        entry = MetadataEntry('name_only')

        self.assertEqual(entry.name, 'name_only')
        self.assertFalse(entry.mandatory)
        self.assertIsNone(entry.defaultValue)

    def test_initialization_with_all_params(self):
        """Test creating an entry with all parameters."""
        entry = MetadataEntry(
            name='full_entry',
            mandatory=True,
            defaultValue=42
        )

        self.assertEqual(entry.name, 'full_entry')
        self.assertTrue(entry.mandatory)
        self.assertEqual(entry.defaultValue, 42)

    def test_initialization_default_mandatory(self):
        """Test that mandatory defaults to False."""
        entry = MetadataEntry('test')

        self.assertFalse(entry.mandatory)

    def test_initialization_default_value_none(self):
        """Test that defaultValue defaults to None."""
        entry = MetadataEntry('test')

        self.assertIsNone(entry.defaultValue)

    def test_initialization_empty_string_name(self):
        """Test creating an entry with empty name."""
        entry = MetadataEntry('')

        self.assertEqual(entry.name, '')

    def test_initialization_different_default_values(self):
        """Test various default value types."""
        string_entry = MetadataEntry('str', defaultValue='text')
        int_entry = MetadataEntry('int', defaultValue=123)
        float_entry = MetadataEntry('float', defaultValue=3.14)
        bool_entry = MetadataEntry('bool', defaultValue=True)
        list_entry = MetadataEntry('list', defaultValue=[1, 2, 3])

        self.assertEqual(string_entry.defaultValue, 'text')
        self.assertEqual(int_entry.defaultValue, 123)
        self.assertEqual(float_entry.defaultValue, 3.14)
        self.assertTrue(bool_entry.defaultValue)
        self.assertEqual(list_entry.defaultValue, [1, 2, 3])

    # Tests for fromDict()
    def test_from_dict_with_name_only(self):
        """Test deserialization with only name."""
        data = {'name': 'dict_entry'}
        entry = MetadataEntry.fromDict(data)

        self.assertEqual(entry.name, 'dict_entry')
        self.assertFalse(entry.mandatory)
        self.assertIsNone(entry.defaultValue)

    def test_from_dict_with_mandatory(self):
        """Test deserialization with mandatory flag."""
        data = {'name': 'req_field', 'mandatory': True}
        entry = MetadataEntry.fromDict(data)

        self.assertEqual(entry.name, 'req_field')
        self.assertTrue(entry.mandatory)

    def test_from_dict_with_default_value(self):
        """Test deserialization with default value."""
        data = {'name': 'opt_field', 'defaultValue': 'auto'}
        entry = MetadataEntry.fromDict(data)

        self.assertEqual(entry.name, 'opt_field')
        self.assertEqual(entry.defaultValue, 'auto')

    def test_from_dict_with_all_fields(self):
        """Test deserialization with all fields."""
        data = {'name': 'complete', 'mandatory': False, 'defaultValue': 99}
        entry = MetadataEntry.fromDict(data)

        self.assertEqual(entry.name, 'complete')
        self.assertFalse(entry.mandatory)
        self.assertEqual(entry.defaultValue, 99)

    # Tests for toDict()
    def test_to_dict_basic(self):
        """Test serialization of basic entry."""
        entry = MetadataEntry('basic')
        result = entry.toDict()

        self.assertEqual(result, {'name': 'basic', 'mandatory': False, 
                                  'defaultValue': None})

    def test_to_dict_complete(self):
        """Test serialization of complete entry."""
        entry = MetadataEntry('full', mandatory=True, defaultValue='val')
        result = entry.toDict()

        self.assertEqual(result['name'], 'full')
        self.assertTrue(result['mandatory'])
        self.assertEqual(result['defaultValue'], 'val')

    def test_to_dict_round_trip(self):
        """Test that toDict followed by fromDict produces equivalent entry."""
        original = MetadataEntry('round', mandatory=True, defaultValue='trip')
        serialized = original.toDict()
        deserialized = MetadataEntry.fromDict(serialized)

        self.assertEqual(deserialized.name, original.name)
        self.assertEqual(deserialized.mandatory, original.mandatory)
        self.assertEqual(deserialized.defaultValue, original.defaultValue)

    # Tests for attribute access
    def test_name_access(self):
        """Test name attribute is accessible."""
        entry = MetadataEntry('my_field_name')
        self.assertEqual(entry.name, 'my_field_name')

    def test_mandatory_access(self):
        """Test mandatory attribute is accessible."""
        entry = MetadataEntry('req', mandatory=True)
        self.assertTrue(entry.mandatory)

    def test_default_value_access(self):
        """Test defaultValue attribute is accessible."""
        entry = MetadataEntry('opt', defaultValue='my_default')
        self.assertEqual(entry.defaultValue, 'my_default')

class TestMetadataList(unittest.TestCase):
    """
    The test cases for MetadataList.
    """
    def _create_single_entry(self) -> list[MetadataEntry]:
        """Helper method to create a single entry."""
        return [MetadataEntry('single_field')]

    def _create_multiple_entries(self) -> list[MetadataEntry]:
        """Helper method to create multiple entries."""
        return [
            MetadataEntry('field1', mandatory=True),
            MetadataEntry('field2', mandatory=False, defaultValue='auto'),
            MetadataEntry('field3', mandatory=False, defaultValue=0)
        ]

    def _create_json_data(self) -> str:
        """Helper method to create sample JSON data."""
        return '[{"name": "json_field1", "mandatory": true}, \
                 {"name": "json_field2", "defaultValue": "test"}]'

    # Tests for MetadataList.__init__()
    def test_initialization_with_empty_list(self):
        """Test creating a list with empty entries."""
        metadata = MetadataList([])

        self.assertEqual(len(metadata.entries), 0)

    def test_initialization_with_single_entry(self):
        """Test creating a list with one entry."""
        entries = self._create_single_entry()
        metadata = MetadataList(entries)

        self.assertEqual(len(metadata.entries), 1)
        self.assertEqual(metadata.entries[0].name, 'single_field')

    def test_initialization_with_multiple_entries(self):
        """Test creating a list with multiple entries."""
        entries = self._create_multiple_entries()
        metadata = MetadataList(entries)

        self.assertEqual(len(metadata.entries), 3)
        self.assertEqual(metadata.entries[0].name, 'field1')
        self.assertEqual(metadata.entries[1].name, 'field2')
        self.assertEqual(metadata.entries[2].name, 'field3')

    def test_initialization_preserves_order(self):
        """Test that entry order is preserved."""
        entries = [
            MetadataEntry('first'),
            MetadataEntry('second'),
            MetadataEntry('third')
        ]
        metadata = MetadataList(entries)

        self.assertEqual(metadata.entries[0].name, 'first')
        self.assertEqual(metadata.entries[1].name, 'second')
        self.assertEqual(metadata.entries[2].name, 'third')

    # Tests for __iter__()
    def test_iteration_over_entries(self):
        """Test iterating over entries in the list."""
        entries = self._create_multiple_entries()
        metadata = MetadataList(entries)

        names = [entry.name for entry in metadata]
        self.assertEqual(names, ['field1', 'field2', 'field3'])

    def test_iteration_over_empty_list(self):
        """Test iterating over empty list."""
        metadata = MetadataList([])

        count = sum(1 for _ in metadata)
        self.assertEqual(count, 0)

    def test_iteration_preserves_original_list(self):
        """Test that iteration doesn't modify the original list."""
        entries = [MetadataEntry('original')]
        metadata = MetadataList(entries)

        _ = list(metadata)  # Consume iterator
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].name, 'original')

    # Tests for getByName()
    def test_get_by_name_finds_entry(self):
        """Test that getByName returns the correct entry."""
        entries = [
            MetadataEntry('field_a'),
            MetadataEntry('field_b', mandatory=True)
        ]
        metadata = MetadataList(entries)

        result = metadata.getByName('field_b')
        self.assertEqual(result.name, 'field_b')
        self.assertTrue(result.mandatory)

    def test_get_by_name_first_entry(self):
        """Test getByName with first entry in list."""
        entries = [MetadataEntry('first'), MetadataEntry('second')]
        metadata = MetadataList(entries)

        result = metadata.getByName('first')
        self.assertEqual(result.name, 'first')

    def test_get_by_name_last_entry(self):
        """Test getByName with last entry in list."""
        entries = [MetadataEntry('first'), MetadataEntry('last')]
        metadata = MetadataList(entries)

        result = metadata.getByName('last')
        self.assertEqual(result.name, 'last')

    def test_get_by_name_not_found(self):
        """Test that getByName raises StopIteration when entry not found."""
        metadata = MetadataList([MetadataEntry('existing')])

        with self.assertRaises(StopIteration):
            _ = metadata.getByName('nonexistent')

    # Tests for fromJSON()
    def test_from_json_valid_data(self):
        """Test deserialization from valid JSON."""
        json_data = '[{"name": "field_a", "mandatory": false}]'
        metadata = MetadataList.fromJSON(json_data)

        self.assertEqual(len(metadata.entries), 1)
        self.assertEqual(metadata.entries[0].name, 'field_a')
        self.assertFalse(metadata.entries[0].mandatory)

    def test_from_json_multiple_entries(self):
        """Test deserialization with multiple entries."""
        json_data = '[\
            {"name": "entry1"}, \
            {"name": "entry2", "mandatory": true, "defaultValue": "val"}\
        ]'
        metadata = MetadataList.fromJSON(json_data)

        self.assertEqual(len(metadata.entries), 2)
        self.assertEqual(metadata.entries[0].name, 'entry1')
        self.assertEqual(metadata.entries[1].name, 'entry2')
        self.assertTrue(metadata.entries[1].mandatory)
        self.assertEqual(metadata.entries[1].defaultValue, 'val')

    def test_from_json_empty_list(self):
        """Test deserialization from empty list."""
        json_data = '[]'
        metadata = MetadataList.fromJSON(json_data)

        self.assertEqual(len(metadata.entries), 0)

    # Tests for toJSON()
    def test_to_json_empty_list(self):
        """Test serialization of empty list."""
        metadata = MetadataList([])
        result = metadata.toJSON()

        self.assertEqual(result, '[]')

    def test_to_json_single_entry(self):
        """Test serialization with single entry."""
        entries = [MetadataEntry('only_one', mandatory=True)]
        metadata = MetadataList(entries)
        result = metadata.toJSON()

        parsed = json.loads(result)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]['name'], 'only_one')
        self.assertTrue(parsed[0]['mandatory'])

    def test_to_json_multiple_entries(self):
        """Test serialization with multiple entries."""
        entries = self._create_multiple_entries()
        metadata = MetadataList(entries)
        result = metadata.toJSON()

        parsed = json.loads(result)
        self.assertEqual(len(parsed), 3)
        self.assertEqual(parsed[0]['name'], 'field1')
        self.assertTrue(parsed[0]['mandatory'])
        self.assertEqual(parsed[1]['defaultValue'], 'auto')

    def test_to_json_round_trip(self):
        """Test that toJSON followed by fromJSON produces equivalent list."""
        entries = [
            MetadataEntry('round', mandatory=True, defaultValue='trip')
        ]
        original = MetadataList(entries)
        serialized = original.toJSON()
        deserialized = MetadataList.fromJSON(serialized)

        self.assertEqual(len(deserialized.entries), len(original.entries))
        self.assertEqual(deserialized.entries[0].name,original.entries[0].name)
        self.assertEqual(deserialized.entries[0].mandatory,
                         original.entries[0].mandatory)
        self.assertEqual(deserialized.entries[0].defaultValue,
                         original.entries[0].defaultValue)

    # Tests for attribute access
    def test_entries_attribute_access(self):
        """Test entries attribute is accessible."""
        entries = [MetadataEntry('test')]
        metadata = MetadataList(entries)

        self.assertIsNotNone(metadata.entries)
        self.assertEqual(len(metadata.entries), 1)


if __name__ == '__main__':
    unittest.main()
