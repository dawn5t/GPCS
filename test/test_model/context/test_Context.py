#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr  6 20:06:43 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.context.Context import BaseContext
from model.context.Unit import BaseUnit, ReplicationUnit, TranscriptionUnit


class TestBaseContext(unittest.TestCase):
    """
    The test cases for BaseContext.
    """
    
    def setUp(self) -> None:
        pass

    def tearDown(self) -> None:
        pass
    
    # Tests for BaseContext.__init__()
    def test_initialization_with_required_params(self):
        """Test creating a context with required parameters only."""
        context = BaseContext(1, 'plasmid', 'E coli')
        
        self.assertEqual(context.ID, 1)
        self.assertEqual(context.contextType, 'plasmid')
        self.assertEqual(context.host, 'E coli')
        self.assertEqual(context.name, '')
        self.assertIsInstance(context.references, ReferenceList)
        self.assertIsNone(context.unit)
    
    def test_initialization_with_optional_params(self):
        """Test creating a context with all parameters."""
        refs = ReferenceList()
        unit = BaseUnit('testUnit')
        context = BaseContext(2, 'chromosome', 'Bacteria', 'context_name', 
                              refs, unit)
        
        self.assertEqual(context.ID, 2)
        self.assertEqual(context.name, 'context_name')
        self.assertEqual(context.references, refs)
        self.assertEqual(context.unit, unit)
    
    def test_initialization_default_references(self):
        """Test that references default to empty ReferenceList."""
        context = BaseContext(3, 'plasmid', 'Host')
        
        self.assertIsInstance(context.references, ReferenceList)
        self.assertEqual(len(context.references), 0)
    
    # Tests for BaseContext.__eq__()
    def test_equality_same_context(self):
        """Test equality between identical contexts."""
        context1 = BaseContext(1, 'type', 'host')
        context2 = BaseContext(1, 'type', 'host')
        
        self.assertEqual(context1, context2)
    
    def test_equality_different_context_type(self):
        """Test inequality when contextType differs."""
        context1 = BaseContext(1, 'plasmid', 'host')
        context2 = BaseContext(1, 'chromosome', 'host')
        
        self.assertNotEqual(context1, context2)
    
    def test_equality_different_host(self):
        """Test inequality when host differs."""
        context1 = BaseContext(1, 'type', 'E coli')
        context2 = BaseContext(1, 'type', 'Bacteria')
        
        self.assertNotEqual(context1, context2)
    
    def test_equality_different_name(self):
        """Test inequality when name differs."""
        context1 = BaseContext(1, 'type', 'host', 'name1')
        context2 = BaseContext(1, 'type', 'host', 'name2')
        
        self.assertNotEqual(context1, context2)
    
    def test_equality_different_unit(self):
        """Test inequality when unit differs."""
        unit1 = BaseUnit('u1')
        unit2 = BaseUnit('u2')
        context1 = BaseContext(1, 'type', 'host', '', None, unit1)
        context2 = BaseContext(1, 'type', 'host', '', None, unit2)
        
        self.assertNotEqual(context1, context2)
    
    def test_equality_with_children_in_unit(self):
        """Test equality with units containing children."""
        child1 = BaseUnit('child')
        unit1 = ReplicationUnit('unit', None, child1)
        unit2 = ReplicationUnit('unit', None, child1)
        context1 = BaseContext(1, 'type', 'host', '', None, unit1)
        context2 = BaseContext(1, 'type', 'host', '', None, unit2)
        
        self.assertEqual(context1, context2)
    
    def test_equality_not_base_context(self):
        """Test inequality with non-BaseContext object."""
        context = BaseContext(1, 'type', 'host')
        
        self.assertNotEqual(context, 123)
        self.assertNotEqual(context, 'string')
    
    # Tests for BaseContext.toDict() (requires unit to be non-None)
    def test_to_dict_with_unit(self):
        """Test serialization with unit."""
        child = BaseUnit('child_part')
        unit = TranscriptionUnit('trans_unit', None, child, child, child)
        context = BaseContext(1, 'type', 'host', '', None, unit)
        result = context.toDict()
        
        self.assertIsNotNone(result['unit'])
        self.assertEqual(result['unit']['name'], 'trans_unit')
        self.assertEqual(result['ID'], 1)
        self.assertEqual(result['contextType'], 'type')
        self.assertEqual(result['host'], 'host')


if __name__ == '__main__':
    unittest.main()
