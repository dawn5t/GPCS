#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Aug 19 12:24:28 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.8-27B
"""

import os
import shutil
import tempfile
import unittest
from infrastructure.database.StaticIndex import StaticIdList, BaseStaticIndex


class TestStaticIdList(unittest.TestCase):
    """
    The test cases for StaticIdList.
    """
    def setUp(self):
        self.tempDirectory = tempfile.mkdtemp()
        self.idList = StaticIdList(self.tempDirectory)
    
    def tearDown(self):
        if os.path.exists(self.tempDirectory):
            shutil.rmtree(self.tempDirectory)
    
    # Tests for __init__()
    def test_initialization_creates_file(self):
        """Test that a new ID list file is created."""
        self.assertTrue(os.path.isfile(
            os.path.join(self.tempDirectory, StaticIdList.idFilename)))
    
    def test_initialization_empty_file(self):
        """Test that a new ID list is empty."""
        self.assertEqual(self.idList.count(), 0)
        self.assertEqual(self.idList.getAll(), [])
    
    # Tests for count()
    def test_count_after_add(self):
        """Test that count reflects added identities."""
        self.idList.add(1)
        self.idList.add(2)
        self.idList.add(3)
        self.assertEqual(self.idList.count(), 3)
    
    # Tests for getAll()
    def test_get_all_sorted(self):
        """Test that getAll returns identities in sorted order."""
        self.idList.add(10)
        self.idList.add(3)
        self.idList.add(7)
        self.assertEqual(self.idList.getAll(), [3, 7, 10])
    
    def test_get_all_duplicate_not_repeated(self):
        """Test that adding the same identity twice stores it once."""
        self.idList.add(5)
        self.idList.add(5)
        self.assertEqual(self.idList.count(), 1)
        self.assertEqual(self.idList.getAll(), [5])
    
    # Tests for _length()
    def test_length_one_byte(self):
        """Test that identities up to 255 need one byte."""
        self.assertEqual(self.idList._length(0), 0)
        self.assertEqual(self.idList._length(1), 1)
        self.assertEqual(self.idList._length(255), 1)
    
    def test_length_two_bytes(self):
        """Test that identities up to 65535 need two bytes."""
        self.assertEqual(self.idList._length(256), 2)
        self.assertEqual(self.idList._length(65535), 2)
    
    def test_length_three_bytes(self):
        """Test that larger identities need more bytes."""
        self.assertEqual(self.idList._length(65536), 3)
        self.assertEqual(self.idList._length(16777215), 3)
    
    # Tests for index()
    def test_index_found(self):
        """Test that index returns the stored position of an identity."""
        self.idList.add(3)
        self.idList.add(7)
        self.idList.add(10)
        self.assertEqual(self.idList.index(3), 0)
        self.assertEqual(self.idList.index(10), 2)
    
    def test_index_not_found(self):
        """Test that index returns None for missing identities."""
        self.idList.add(1)
        self.assertEqual(self.idList.index(2), None)
        self.assertEqual(self.idList.index(0), None)
    
    def test_index_empty_list(self):
        """Test that index returns None on an empty list."""
        self.assertEqual(self.idList.index(1), None)
    
    # Tests for add()
    def test_add_growth_of_length(self):
        """Test adding identities that require a longer representation."""
        self.idList.add(255)
        self.idList.add(256)
        self.assertEqual(self.idList.count(), 2)
        self.assertEqual(self.idList.getAll(), [255, 256])
    
    # Tests for clear()
    def test_clear_removes_all(self):
        """Test that clear empties the list."""
        self.idList.add(1)
        self.idList.add(2)
        self.idList.add(3)
        self.idList.clear()
        self.assertEqual(self.idList.count(), 0)
        self.assertEqual(self.idList.getAll(), [])
    
    # Tests for delete()
    def test_delete_middle_entry(self):
        """Test deleting a middle identity."""
        self.idList.add(1)
        self.idList.add(2)
        self.idList.add(3)
        self.idList.delete(2)
        self.assertEqual(self.idList.count(), 2)
        self.assertEqual(self.idList.getAll(), [1, 3])
    
    def test_delete_missing_identity(self):
        """Test deleting an identity that does not exist."""
        self.idList.add(1)
        self.idList.add(2)
        self.idList.delete(99)
        self.assertEqual(self.idList.count(), 2)
        self.assertEqual(self.idList.getAll(), [1, 2])
    
    def test_delete_then_index(self):
        """Test that index reflects a deletion."""
        self.idList.add(1)
        self.idList.add(2)
        self.idList.add(3)
        self.idList.delete(1)
        self.assertEqual(self.idList.index(1), None)
        self.assertEqual(self.idList.index(2), 0)
        self.assertEqual(self.idList.index(3), 1)


class TestBaseStaticIndex(unittest.TestCase):
    """
    The test cases for BaseStaticIndex.
    """
    def setUp(self):
        self.tempDirectory = tempfile.mkdtemp()
    
    def _index(self, name: str) -> BaseStaticIndex:
        """Helper to create a BaseStaticIndex inside a named subdirectory."""
        return BaseStaticIndex(os.path.join(self.tempDirectory, name))

    def tearDown(self):
        if os.path.exists(self.tempDirectory):
            shutil.rmtree(self.tempDirectory)
    
    # Tests for __init__()
    def test_initialization_creates_directory(self):
        """Test that the index directory is created."""
        index = self._index('test_index')
        self.assertTrue(os.path.isdir(index.path))
    
    def test_initialization_empty(self):
        """Test that a new index has no entries."""
        index = self._index('test_index2')
        self.assertEqual(index.count(), 0)
        self.assertEqual(index.IDs(), [])
    
    # Tests for count() and IDs()
    def test_count_with_entries(self):
        """Test that count reflects added entries."""
        index = self._index('count_test')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two'})
        self.assertEqual(index.count(), 2)
    
    def test_ids_with_entries(self):
        """Test that IDs returns all entry IDs in sorted order."""
        index = self._index('ids_test')
        index.add(10, {'name': 'ten'})
        index.add(3, {'name': 'three'})
        index.add(7, {'name': 'seven'})
        self.assertEqual(index.IDs(), [3, 7, 10])
    
    # Tests for metadataKeys()
    def test_metadata_keys_empty(self):
        """Test that a new index has no metadata keys."""
        index = self._index('keys_empty')
        self.assertEqual(index.metadataKeys(), [])
    
    def test_metadata_keys_after_add(self):
        """Test that metadata keys are recorded after an add."""
        index = self._index('keys_add')
        index.add(1, {'name': 'one', 'value': 1})
        self.assertEqual(sorted(index.metadataKeys()), ['name', 'value'])
    
    def test_metadata_keys_updated_on_extra_key(self):
        """Test that keys grow when an entry adds a new key."""
        index = self._index('keys_extra')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two', 'extra': 'x'})
        self.assertEqual(sorted(index.metadataKeys()), 
                         ['extra', 'name'])
    
    # Tests for metadata()
    def test_metadata_found(self):
        """Test retrieving the metadata of an entry."""
        index = self._index('metadata_found')
        index.add(1, {'name': 'one', 'value': 5})
        self.assertEqual(index.metadata(1), {'name': 'one', 'value': 5})
    
    def test_metadata_not_found(self):
        """Test that metadata of a missing entry is empty."""
        index = self._index('metadata_missing')
        index.add(1, {'name': 'one'})
        self.assertEqual(index.metadata(2), {})
    
    def test_metadata_missing_key_is_none(self):
        """Test that entries lacking a key read as None."""
        index = self._index('metadata_none')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two', 'extra': 'x'})
        self.assertEqual(index.metadata(1), {'name': 'one', 'extra': None})
        self.assertEqual(index.metadata(2), {'name': 'two', 'extra': 'x'})
    
    # Tests for add()
    def test_add_updates_existing(self):
        """Test that adding an existing ID updates its metadata."""
        index = self._index('add_update')
        index.add(1, {'name': 'one'})
        index.add(1, {'name': 'uno'})
        self.assertEqual(index.count(), 1)
        self.assertEqual(index.metadata(1), {'name': 'uno'})
    
    def test_add_keeps_order(self):
        """Test that entry order follows the key header order."""
        index = self._index('add_order')
        index.add(1, {'b': 'first_b', 'a': 'first_a'})
        index.add(2, {'b': 'second_b', 'a': 'second_a'})
        self.assertEqual(index.metadata(1), 
                         {'a': 'first_a', 'b': 'first_b'})
        self.assertEqual(index.metadata(2), 
                         {'a': 'second_a', 'b': 'second_b'})
    
    # Tests for delete()
    def test_delete_existing(self):
        """Test deleting an existing entry."""
        index = self._index('del_existing')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two'})
        index.add(3, {'name': 'three'})
        index.delete(2)
        self.assertEqual(index.count(), 2)
        self.assertEqual(index.IDs(), [1, 3])
        self.assertEqual(index.metadata(2), {})
    
    def test_delete_missing(self):
        """Test deleting a non-existing entry is a no-op."""
        index = self._index('del_missing')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two'})
        index.delete(99)
        self.assertEqual(index.count(), 2)
        self.assertEqual(index.IDs(), [1, 2])
    
    def test_delete_preserves_entries(self):
        """Test that other entries survive a deletion."""
        index = self._index('del_preserve')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two'})
        index.add(3, {'name': 'three'})
        index.delete(1)
        self.assertEqual(index.metadata(2), {'name': 'two'})
        self.assertEqual(index.metadata(3), {'name': 'three'})
    
    # Tests for clear()
    def test_clear_removes_all_entries(self):
        """Test that clear empties the index."""
        index = self._index('clear_test')
        index.add(1, {'name': 'one'})
        index.add(2, {'name': 'two'})
        index.add(3, {'name': 'three'})
        index.clear()
        self.assertEqual(index.count(), 0)
        self.assertEqual(index.IDs(), [])
        self.assertEqual(index.metadataKeys(), [])
    
    def test_clear_allows_reuse(self):
        """Test that entries can be re-added after clear."""
        index = self._index('clear_reuse')
        index.add(1, {'name': 'one'})
        index.clear()
        index.add(1, {'name': 'uno'})
        self.assertEqual(index.count(), 1)
        self.assertEqual(index.metadata(1), {'name': 'uno'})
    
    # Tests for serializePrimitve()
    def test_serialize_primitive_none(self):
        """Test that None serializes to an empty string."""
        self.assertEqual(BaseStaticIndex.serializePrimitive(None), '')
    
    def test_serialize_primitive_int(self):
        """Test that integers serialize to decimal strings."""
        self.assertEqual(BaseStaticIndex.serializePrimitive(42), '42')
    
    def test_serialize_primitive_float(self):
        """Test that floats serialize to decimal strings."""
        self.assertEqual(BaseStaticIndex.serializePrimitive(3.14), '3.14')
    
    def test_serialize_primitive_string(self):
        """Test that strings are quoted and escaped."""
        self.assertEqual(BaseStaticIndex.serializePrimitive('plain'), 
                         '"plain"')
        self.assertEqual(BaseStaticIndex.serializePrimitive('a"b'), 
                         '"a\\"b"')
    
    def test_serialize_primitive_unsupported(self):
        """Test that unsupported types raise ValueError."""
        with self.assertRaises(ValueError):
            BaseStaticIndex.serializePrimitive(object())
    
    # Tests for unserializePrimitive()
    def test_unserialize_primitive_empty(self):
        """Test that an empty string unserializes to None."""
        self.assertIsNone(BaseStaticIndex.unserializePrimitive(''))
    
    def test_unserialize_primitive_int(self):
        """Test that decimal strings unserialize to integers."""
        self.assertEqual(BaseStaticIndex.unserializePrimitive('123'), 123)
    
    def test_unserialize_primitive_float(self):
        """Test that numeric strings unserialize to floats."""
        self.assertEqual(BaseStaticIndex.unserializePrimitive('1.5'), 1.5)
    
    def test_unserialize_quoted_string(self):
        """Test that quoted strings unserialize with the quotes removed."""
        self.assertEqual(
            BaseStaticIndex.unserializePrimitive('"text"'), 'text')
    
    # Tests for serializeArray() and unserializeArray()
    def test_array_round_trip(self):
        """Test that arrays survive serialization round trips."""
        values = ['a', 'b', 'c']
        string = BaseStaticIndex.serializeArray(values)
        self.assertEqual(BaseStaticIndex.unserializeArray(string), values)
    
    def test_serialize_array_empty(self):
        """Test that an empty array serializes to '[]'."""
        string = BaseStaticIndex.serializeArray([])
        self.assertEqual(string, '[]')
    
    def test_serialize_array_contains_brackets(self):
        """Test that array strings use bracket delimiters."""
        string = BaseStaticIndex.serializeArray([1])
        self.assertTrue(string.startswith('['))
        self.assertTrue(string.endswith(']'))
    
    # Tests for serializeMetadata() and unserializeMetadata()
    def test_metadata_serialize_round_trip(self):
        """Test that metadata fields survive a serialization round trip."""
        metadata = {'name': 'entry', 'value': 7, 'tag': 'x'}
        keys = ['name', 'value', 'tag']
        string = BaseStaticIndex.serializeMetadata(metadata, keys)
        values = BaseStaticIndex.unserializeMetadata(string)
        self.assertEqual(dict(zip(keys, values)), metadata)
    
    def test_metadata_round_trip_with_none(self):
        """Test that missing values round trip as None."""
        metadata = {'name': 'entry', 'value': None, 'tag': None}
        keys = ['name', 'value', 'tag']
        string = BaseStaticIndex.serializeMetadata(metadata, keys)
        values = BaseStaticIndex.unserializeMetadata(string)
        self.assertEqual(dict(zip(keys, values)), metadata)
    
    def test_metadata_round_trip_with_array(self):
        """Test that array values round trip as lists."""
        metadata = {'name': 'entry', 'parts': ['a', 'b'], 'count': 2}
        keys = ['name', 'parts', 'count']
        string = BaseStaticIndex.serializeMetadata(metadata, keys)
        values = BaseStaticIndex.unserializeMetadata(string)
        self.assertEqual(dict(zip(keys, values)), metadata)
    
    def test_metadata_round_trip_through_add(self):
        """Test a full round trip through add and metadata."""
        index = self._index('full_round_trip')
        metadata = {'name': 'entry', 'value': 7, 'parts': ['a', 'b']}
        index.add(1, metadata)
        self.assertEqual(index.metadata(1), metadata)


if __name__ == '__main__':
    unittest.main()
