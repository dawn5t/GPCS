#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 16:29:24 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.Functionality import \
    BaseFunctionality, PromoterFunctionality, RbsFunctionality, \
    TerminatorFunctionality
from model.part.PropertyCollection import ConditionalProperty


class TestBaseFunctionality(unittest.TestCase):
    """
    The test cases for BaseFunctionality.
    """
    # Tests for __init__()
    def test_initialization_with_default_name(self):
        """Test creating a functionality with default name."""
        func = BaseFunctionality()

        self.assertEqual(func.name, '')
        self.assertIsInstance(func.properties, dict)
        self.assertEqual(len(func.properties), 0)

    def test_initialization_with_custom_name(self):
        """Test creating a functionality with custom name."""
        func = BaseFunctionality('CustomFunctionality')

        self.assertEqual(func.name, 'CustomFunctionality')
        self.assertIsInstance(func.properties, dict)

class TestPromoterFunctionality(unittest.TestCase):
    """Unit tests for PromoterFunctionality class."""
    # Test PromoterFunctionality initialization
    def test_promoter_functionality_default_name(self):
        """Test creating a PromoterFunctionality with default name."""
        func = PromoterFunctionality()

        self.assertEqual(func.name, 'Promoter')
        self.assertIn('strength', func.properties)
        self.assertIsInstance(func.properties['strength'], ConditionalProperty)

    def test_promoter_functionality_custom_name(self):
        """Test creating a PromoterFunctionality with custom name."""
        func = PromoterFunctionality('CustomPromoter')

        self.assertEqual(func.name, 'CustomPromoter')
        self.assertIn('strength', func.properties)
    
    # Tests for inheritance
    def test_promoter_is_base_functionality(self):
        """Test that PromoterFunctionality is a subclass of BaseFunctionality."""
        func = PromoterFunctionality()
        self.assertIsInstance(func, BaseFunctionality)

    # Test properties structure consistency
    def test_promoter_properties_structure(self):
        """Test that PromoterFunctionality has correct properties structure."""
        func = PromoterFunctionality()
        
        self.assertEqual(len(func.properties), 1)
        self.assertEqual(func.properties['strength'].name, 'strength')

class TestRbsFunctionality(unittest.TestCase):
    """Unit tests for RbsFunctionality class."""
    # Test RbsFunctionality initialization
    def test_rbs_functionality_default_name(self):
        """Test creating an RbsFunctionality with default name."""
        func = RbsFunctionality()

        self.assertEqual(func.name, 'RBS')
        self.assertIn('strength', func.properties)
        self.assertIsInstance(func.properties['strength'], ConditionalProperty)

    def test_rbs_functionality_custom_name(self):
        """Test creating an RbsFunctionality with custom name."""
        func = RbsFunctionality('5UTR')

        self.assertEqual(func.name, '5UTR')
        self.assertIn('strength', func.properties)
    
    def test_rbs_is_base_functionality(self):
        """Test that RbsFunctionality is a subclass of BaseFunctionality."""
        func = RbsFunctionality()
        self.assertIsInstance(func, BaseFunctionality)

    def test_rbs_properties_structure(self):
        """Test that RbsFunctionality has correct properties structure."""
        func = RbsFunctionality()
        
        self.assertEqual(len(func.properties), 1)
        self.assertEqual(func.properties['strength'].name, 'strength')

class TestTerminatorFunctionality(unittest.TestCase):
    """Unit tests for TerminatorFunctionality class."""
    # Test TerminatorFunctionality initialization
    def test_terminator_functionality_default_name(self):
        """Test creating a TerminatorFunctionality with default name."""
        func = TerminatorFunctionality()

        self.assertEqual(func.name, 'Terminator')
        self.assertIn('strength', func.properties)
        self.assertIsInstance(func.properties['strength'], ConditionalProperty)

    def test_terminator_functionality_custom_name(self):
        """Test creating a TerminatorFunctionality with custom name."""
        func = TerminatorFunctionality('CustomTerminator')

        self.assertEqual(func.name, 'CustomTerminator')
        self.assertIn('strength', func.properties)

    def test_terminator_is_base_functionality(self):
        """Test that TerminatorFunctionality is a subclass of BaseFunctionality."""
        func = TerminatorFunctionality()
        self.assertIsInstance(func, BaseFunctionality)

    def test_terminator_properties_structure(self):
        """Test that TerminatorFunctionality has correct properties structure."""
        func = TerminatorFunctionality()
        
        self.assertEqual(len(func.properties), 1)
        self.assertEqual(func.properties['strength'].name, 'strength')


if __name__ == '__main__':
    unittest.main()
