#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:55:30 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.Reference import BaseReference


class TestReferenceList(unittest.TestCase):
    """
    The test cases for ReferenceList.
    """
    def setUp(self) -> None:
        self.ref1 = BaseReference('ID1', 'ns1')
        self.ref2 = BaseReference('ID2', 'ns2')
        self.ref3 = BaseReference('ID3', 'ns3')
    
    def test_init_empty(self):
        """Test initialization with no references."""
        result = ReferenceList()
        
        self.assertEqual(len(result), 0)
    
    def test_init_with_references(self):
        """Test initialization with references."""
        result = ReferenceList([self.ref1, self.ref2])
        
        self.assertEqual(len(result), 2)
    
    def test_init_none_references(self):
        """Test initialization with None references."""
        result = ReferenceList(None)
        
        self.assertEqual(len(result), 0)
    
    def test_remove_duplicates(self):
        """Test that duplicate references are removed."""
        ref1_copy = BaseReference('ID1', 'ns1')
        result = ReferenceList([self.ref1, ref1_copy, self.ref2])
        
        # Ref1 and ref1_copy shall be considered as duplicates
        self.assertEqual(len(result), 2)
    
    def test_iter(self):
        """Test iteration over references."""
        result = ReferenceList([self.ref1, self.ref2])
        
        collected = list(result)
        self.assertEqual(len(collected), 2)
        self.assertIn(self.ref1, collected)
        self.assertIn(self.ref2, collected)
    
    def test_len(self):
        """Test getting length of reference list."""
        result = ReferenceList([self.ref1, self.ref2, self.ref3])
        
        self.assertEqual(len(result), 3)
    
    def test_equality(self):
        """Test equality comparison."""
        ref1_copy = BaseReference('ID1', 'ns1')
        ref1_newlist = [ref1_copy]
        
        list1 = ReferenceList([self.ref1])
        list2 = ReferenceList(ref1_newlist)
        
        self.assertEqual(list1, list2)
    
    def test_inequality_different_lengths(self):
        """Test inequality with different lengths."""
        list1 = ReferenceList([self.ref1, self.ref2])
        list2 = ReferenceList([self.ref1])
        
        self.assertNotEqual(list1, list2)
    
    def test_to_dict(self):
        """Test serialization to dictionary."""
        result = ReferenceList([self.ref1, self.ref2]).toDict()
        
        self.assertEqual(len(result), 2)
        self.assertIn('ID', result[0])
        self.assertIn('namespace', result[0])
    
    def test_from_dict(self):
        """Test deserialization from dictionary."""
        data = [
            {'ID': 'X1', 'namespace': 'N1', 'referenceType': 't1'},
            {'ID': 'X2', 'namespace': 'N2', 'referenceType': 't2'}
        ]
        
        result = ReferenceList.fromDict(data)
        
        self.assertEqual(len(result), 2)
    
    def test_to_json(self):
        """Test serialization to JSON string."""
        result = ReferenceList([self.ref1]).toJSON()
        
        self.assertIn('ID1', result)
        self.assertIn('ns1', result)
    
    def test_from_json(self):
        """Test deserialization from JSON string."""
        jsonData = '[{"ID": "J1", "namespace": "JS", "referenceType": "t1"}, '\
                   '{"ID": "J2", "namespace": "JT", "referenceType": "t2"}]'
        
        result = ReferenceList.fromJSON(jsonData)
        
        self.assertEqual(len(result), 2)
    
    def test_from_IDs(self):
        """Test creating from list of IDs."""
        result = ReferenceList.fromIDs(['A', 'B', 'C'], 'common_ns', 'type1')
        
        self.assertEqual(len(result), 3)
        for ref in result:
            self.assertEqual(ref.namespace, 'common_ns')
            self.assertEqual(ref.referenceType, 'type1')
    
    def test_from_IDs_with_duplicates(self):
        """Test creating from IDs with duplicates."""
        result = ReferenceList.fromIDs(['X', 'Y', 'X', 'Z'])
        
        self.assertEqual(len(result), 3)
        IDs = [ref.ID for ref in result]
        self.assertEqual(IDs, ['X', 'Y', 'Z'])


if __name__ == '__main__':
    unittest.main()
