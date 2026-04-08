#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr  6 20:08:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.context.Unit import \
    BaseUnit, ReplicationUnit, TranscriptionUnit, TranslationUnit, \
    BaseUnitIterator


class TestBaseUnit(unittest.TestCase):
    """
    The test cases for BaseUnit.
    """
    # Tests for BaseUnit.__init__()
    def test_initialization_minimal(self):
        """Test creating a unit with required parameter only."""
        unit = BaseUnit('test_unit')
        
        self.assertEqual(unit.name, 'test_unit')
        self.assertEqual(unit.unitType, '')
        self.assertIsInstance(unit.references, ReferenceList)
        self.assertEqual(len(unit.references), 0)
        self.assertEqual(unit.children, [])
    
    def test_initialization_with_all_params(self):
        """Test creating a unit with all parameters."""
        refs = ReferenceList()
        unit = BaseUnit('complex_unit', 'custom_type', refs)
        
        self.assertEqual(unit.name, 'complex_unit')
        self.assertEqual(unit.unitType, 'custom_type')
        self.assertEqual(unit.references, refs)
        self.assertEqual(unit.children, [])
    
    def test_initialization_default_references(self):
        """Test that references default to empty ReferenceList."""
        unit = BaseUnit('unit')
        
        self.assertIsInstance(unit.references, ReferenceList)
        self.assertEqual(len(unit.references), 0)
    
    # Tests for BaseUnit.__eq__()
    def test_equality_same_unit(self):
        """Test equality between identical units."""
        unit1 = BaseUnit('name', 'type')
        unit2 = BaseUnit('name', 'type')
        
        self.assertEqual(unit1, unit2)
    
    def test_equality_different_name(self):
        """Test inequality when name differs."""
        unit1 = BaseUnit('unit1', 'type')
        unit2 = BaseUnit('unit2', 'type')
        
        self.assertNotEqual(unit1, unit2)
    
    def test_equality_different_type(self):
        """Test inequality when unitType differs."""
        unit1 = BaseUnit('name', 'type1')
        unit2 = BaseUnit('name', 'type2')
        
        self.assertNotEqual(unit1, unit2)
    
    def test_different_classes_not_equal(self):
        """
        Test that different unit classes are not equal even if 
        they have the same properties.
        """
        base = BaseUnit('name', 'type')
        replication = ReplicationUnit('name')
        
        # Manually set unitType to match for comparison
        base.unitType = 'replication'
        base.children = [None, None]
        
        self.assertNotEqual(base, replication)
    
    def test_equality_different_references(self):
        """Test inequality when references differ."""
        from infrastructure.reference.Reference import InternalReference
        
        ref1 = InternalReference('test_ref', 'Internal', 1)
        refs1 = ReferenceList([ref1])
        refs2 = ReferenceList()
        
        unit1 = BaseUnit('name', 'type', refs1)
        unit2 = BaseUnit('name', 'type', refs2)
        
        self.assertNotEqual(unit1, unit2)
    
    def test_equality_different_children(self):
        """Test inequality when children differ."""
        child1 = BaseUnit('child')
        unit1 = BaseUnit('parent', 'type')
        unit1.children = [child1]
        unit2 = BaseUnit('parent', 'type')
        
        self.assertNotEqual(unit1, unit2)
    
    def test_equality_with_children(self):
        """Test equality when children are the same."""
        child = BaseUnit('child')
        unit1 = BaseUnit('parent', 'type')
        unit1.children = [child]
        unit2 = BaseUnit('parent', 'type')
        unit2.children = [child]
        
        self.assertEqual(unit1, unit2)
    
    def test_equality_with_none_children(self):
        """Test equality with None in children list."""
        unit1 = BaseUnit('parent', 'type')
        unit1.children = [None, BaseUnit('child')]
        unit2 = BaseUnit('parent', 'type')
        unit2.children = [None, BaseUnit('child')]
        
        self.assertEqual(unit1, unit2)
    
    def test_equality_not_base_unit(self):
        """Test inequality with non-BaseUnit object."""
        unit = BaseUnit('name', 'type')
        
        self.assertNotEqual(unit, 123)
        self.assertNotEqual(unit, 'string')
    
    # Tests for BaseUnit.toDict()
    def test_to_dict_minimal(self):
        """Test serialization with minimal data."""
        unit = BaseUnit('simple_unit', 'type')
        result = unit.toDict()
        
        self.assertEqual(result['name'], 'simple_unit')
        self.assertEqual(result['unitType'], 'type')
        self.assertIsNotNone(result['references'])
        self.assertEqual(result['children'], [])
    
    def test_to_dict_with_children(self):
        """Test serialization with children."""
        child = BaseUnit('child', 'child_type')
        parent = BaseUnit('parent', 'parent_type')
        parent.children = [child]
        
        result = parent.toDict()
        
        self.assertEqual(result['name'], 'parent')
        self.assertEqual(len(result['children']), 1)
        self.assertEqual(result['children'][0]['name'], 'child')
    
    def test_to_dict_with_none_children(self):
        """Test serialization with None in children."""
        unit = BaseUnit('parent', 'type')
        unit.children = [None, BaseUnit('child'), None]
        
        result = unit.toDict()
        
        self.assertTrue(result['children'][0] is None)
        self.assertIsInstance(result['children'][1], dict)
        self.assertEqual(result['children'][1]['name'], 'child')
        self.assertTrue(result['children'][2] is None)
    
    # Tests for BaseUnitIterator
    def test_iterator_empty_unit(self):
        """Test iterator with unit having no children."""
        unit = BaseUnit('root', 'type')
        iterator = BaseUnitIterator(unit)
        
        result = list(iterator)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], unit)
    
    def test_iterator_single_level(self):
        """Test iterator with single level of children."""
        root = BaseUnit('root', 'type')
        child1 = BaseUnit('child1', 'type1')
        child2 = BaseUnit('child2', 'type2')
        root.children = [child1, child2]
        
        iterator = BaseUnitIterator(root)
        result = list(iterator)
        
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], root)
        # children are visited in depth-first order
        names = [u.name for u in result[1:]]
        self.assertIn('child1', names)
        self.assertIn('child2', names)
    
    def test_iterator_multi_level(self):
        """Test iterator with multiple levels of nesting."""
        root = BaseUnit('root', 'type')
        child1 = BaseUnit('child1', 'type1')
        grandchild1 = BaseUnit('grandchild1', 'gc_type')
        
        child1.children = [grandchild1]
        child2 = BaseUnit('child2', 'type2')
        root.children = [child1, child2]
        
        iterator = BaseUnitIterator(root)
        result = list(iterator)
        
        self.assertEqual(len(result), 4)
        names = [u.name for u in result]
        self.assertIn('root', names)
        self.assertIn('child1', names)
        self.assertIn('grandchild1', names)
        self.assertIn('child2', names)

class TestReplicationUnit(unittest.TestCase):
    """
    The test cases for ReplicationUnit.
    """
    # Tests for ReplicationUnit.__init__()
    def test_initialization_minimal(self):
        """Test initializing with minimal parameters."""
        unit = ReplicationUnit('origin_unit')
        
        self.assertEqual(unit.name, 'origin_unit')
        self.assertEqual(unit.unitType, 'replication')
        self.assertIsInstance(unit.references, ReferenceList)
        self.assertEqual(len(unit.children), 2)
        self.assertIsNone(unit.children[0])  # origin
        self.assertIsNone(unit.children[1])  # payload
    
    def test_initialization_with_origin_and_payload(self):
        """Test initializing with origin and payload."""
        origin = BaseUnit('ori', 'rep_origin')
        payload = BaseUnit('payload_part')
        unit = ReplicationUnit('complete_unit', None, origin, payload)
        
        self.assertEqual(unit.name, 'complete_unit')
        self.assertEqual(unit.children[0], origin)
        self.assertEqual(unit.children[1], payload)
    
    def test_default_unit_type(self):
        """Test that default unitType is replication."""
        unit = ReplicationUnit('unit')
        
        self.assertEqual(unit.unitType, 'replication')

class TestTranscriptionUnit(unittest.TestCase):
    """
    The test cases for TranscriptionUnit.
    """
    # Tests for TranscriptionUnit.__init__()
    def test_initialization_minimal(self):
        """Test initializing with minimal parameters."""
        unit = TranscriptionUnit('trans_unit')
        
        self.assertEqual(unit.name, 'trans_unit')
        self.assertEqual(unit.unitType, 'transcription')
        self.assertEqual(len(unit.children), 3)
        self.assertIsNone(unit.children[0])  # promoter
        self.assertIsNone(unit.children[1])  # RNA
        self.assertIsNone(unit.children[2])  # terminator
    
    def test_initialization_with_all_components(self):
        """Test initializing with promoter, RNA, and terminator."""
        promoter = BaseUnit('promoter_part')
        RNA = BaseUnit('RNA_part')
        terminator = BaseUnit('terminator_part')
        
        unit = TranscriptionUnit('full_trans', None, promoter = promoter, 
                                 RNA = RNA, terminator = terminator)
        
        self.assertEqual(unit.name, 'full_trans')
        self.assertEqual(unit.children[0], promoter)
        self.assertEqual(unit.children[1], RNA)
        self.assertEqual(unit.children[2], terminator)
    
    def test_default_unit_type(self):
        """Test that default unitType is transcription."""
        unit = TranscriptionUnit('unit')
        
        self.assertEqual(unit.unitType, 'transcription')

class TestTranslationUnit(unittest.TestCase):
    """
    The test cases for TranslationUnit.
    """
    # Tests for TranslationUnit.__init__()
    def test_initialization_minimal(self):
        """Test initializing with minimal parameters."""
        unit = TranslationUnit('transl_unit')
        
        self.assertEqual(unit.name, 'transl_unit')
        self.assertEqual(unit.unitType, 'translation')
        self.assertEqual(len(unit.children), 2)
        self.assertIsNone(unit.children[0])  # RBS
        self.assertIsNone(unit.children[1])  # CDS
    
    def test_initialization_with_RBS_and_CDS(self):
        """Test initializing with RBS and CDS."""
        RBS = BaseUnit('RBS_part', 'rbs')
        CDS = BaseUnit('CDS_part', 'cds')
        
        unit = TranslationUnit('full_transl', None, RBS = RBS, CDS = CDS)
        
        self.assertEqual(unit.name, 'full_transl')
        self.assertEqual(unit.children[0], RBS)
        self.assertEqual(unit.children[1], CDS)
    
    def test_default_unit_type(self):
        """Test that default unitType is translation."""
        unit = TranslationUnit('unit')
        
        self.assertEqual(unit.unitType, 'translation')


if __name__ == '__main__':
    unittest.main()
