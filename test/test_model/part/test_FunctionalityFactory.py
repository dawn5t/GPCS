#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 10:30:39 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.FunctionalityFactory import BaseFunctionalityFactory
from model.part.Functionality import \
    BaseFunctionality, PromoterFunctionality, RbsFunctionality,\
    TerminatorFunctionality
from model.part.DerivedPropertyFactory import \
    BaseStrengthFactory, RelativeStrengthFactory, \
    RelativePromoterStrengthFactory, RelativeRbsStrengthFactory, \
    RelativeTerminatorStrengthFactory
from model.part.PropertyFactory import \
    BasePropertyFactory, RelativePropertyFactory


class TestBaseFunctionalityFactory(unittest.TestCase):
    """
    The test cases for BaseFunctionalityFactory.
    """
    # Tests for availableFunctionality()
    def test_available_functionality_returns_list(self):
        """Test that availableFunctionality returns a list of strings."""
        result = BaseFunctionalityFactory.availableFunctionality()

        self.assertIsInstance(result, list)
        self.assertIn('promoter', result)
        self.assertIn('RBS', result)
        self.assertIn('CDS', result)
        self.assertIn('terminator', result)

    def test_available_functionality_has_four_types(self):
        """Test that exactly four functionality types are available."""
        result = BaseFunctionalityFactory.availableFunctionality()

        self.assertEqual(len(result), 4)

    # Tests for createFromName()
    def test_create_promoter_by_name(self):
        """Test creating PromoterFunctionality by name."""
        result = BaseFunctionalityFactory.createFromName('promoter')

        self.assertIsInstance(result, PromoterFunctionality)
        self.assertEqual(result.name, 'Promoter')

    def test_create_rbs_by_lowercase_name(self):
        """Test creating RbsFunctionality with lowercase name."""
        result = BaseFunctionalityFactory.createFromName('rbs')

        self.assertIsInstance(result, RbsFunctionality)
        self.assertEqual(result.name, 'RBS')

    def test_create_terminator_by_mixed_case_name(self):
        """Test creating TerminatorFunctionality with mixed case name."""
        result = BaseFunctionalityFactory.createFromName('TeRmInAtOr')

        self.assertIsInstance(result, TerminatorFunctionality)
        self.assertEqual(result.name, 'Terminator')

    def test_create_cds_by_case_insensitive_name(self):
        """Test creating CDS functionality."""
        result = BaseFunctionalityFactory.createFromName('CDS')

        self.assertIsInstance(result, BaseFunctionality)
        self.assertEqual(result.name, 'CDS')

    def test_create_custom_functionality(self):
        """Test creating custom functionality with unknown name."""
        result = BaseFunctionalityFactory.createFromName('custom_type')

        self.assertIsInstance(result, BaseFunctionality)
        self.assertEqual(result.name, 'custom_type')

    def test_create_from_name_with_whitespace(self):
        """Test that whitespace in name is trimmed."""
        result = BaseFunctionalityFactory.createFromName('  promoter  ')

        self.assertIsInstance(result, PromoterFunctionality)

    # Tests for getPropertyFactory()
    def test_get_strength_property_factory(self):
        """Test getting strength property factory."""
        functionality = BaseFunctionalityFactory.createFromName('promoter')
        result = BaseFunctionalityFactory.getPropertyFactory(
            functionality, 
            'strength'
        )

        self.assertIsInstance(result, BaseStrengthFactory)

    def test_get_non_strength_property_factory(self):
        """Test getting non-strength property factory."""
        functionality = BaseFunctionalityFactory.createFromName('promoter')
        result = BaseFunctionalityFactory.getPropertyFactory(
            functionality, 
            'efficiency'
        )

        self.assertIsInstance(result, BasePropertyFactory)

    def test_get_property_factory_with_source_measures(self):
        """Test getting property factory with custom source measures."""
        functionality = BaseFunctionalityFactory.createFromName('promoter')
        result = BaseFunctionalityFactory.getPropertyFactory(
            functionality,
            'strength',
            sourceMeasures=['signal', 'concentration']
        )

        self.assertIsInstance(result, BaseStrengthFactory)
        self.assertEqual(result.mapper.sourceMeasures, ['signal', 
                                                        'concentration'])

    def test_get_property_factory_without_source_measures(self):
        """Test getting property factory without source measures."""
        functionality = BaseFunctionalityFactory.createFromName('promoter')
        result = BaseFunctionalityFactory.getPropertyFactory(
            functionality, 
            'strength'
        )

        self.assertIsInstance(result, BaseStrengthFactory)
        self.assertEqual(result.mapper.sourceMeasures, ['strength', 
                                                        'concentration'])

    # Tests for getRelativePropertyFactory()
    def test_get_relative_promoter_strength_factory(self):
        """Test getting relative promoter strength factory."""
        base_factory = BaseStrengthFactory()
        functionality = PromoterFunctionality()

        result = BaseFunctionalityFactory.getRelativePropertyFactory(
            base_factory, 
            functionality
        )

        self.assertEqual(result, RelativePromoterStrengthFactory)

    def test_get_relative_rbs_strength_factory(self):
        """Test getting relative RBS strength factory."""
        base_factory = BaseStrengthFactory()
        functionality = RbsFunctionality()

        result = BaseFunctionalityFactory.getRelativePropertyFactory(
            base_factory, 
            functionality
        )

        self.assertEqual(result, RelativeRbsStrengthFactory)

    def test_get_relative_terminator_strength_factory(self):
        """Test getting relative terminator strength factory."""
        base_factory = BaseStrengthFactory()
        functionality = TerminatorFunctionality()

        result = BaseFunctionalityFactory.getRelativePropertyFactory(
            base_factory, 
            functionality
        )

        self.assertEqual(result, RelativeTerminatorStrengthFactory)

    def test_get_relative_strength_factory_for_cds(self):
        """Test getting relative strength factory for CDS."""
        base_factory = BaseStrengthFactory()
        functionality = BaseFunctionality('CDS')
        
        result = BaseFunctionalityFactory.getRelativePropertyFactory(
            base_factory, 
            functionality
        )

        self.assertEqual(result, RelativeStrengthFactory)

    def test_get_relative_property_factory_for_base_factory(self):
        """
        Test getting relative property factory for base factory (non-strength).
        """
        base_factory = BasePropertyFactory()
        functionality = PromoterFunctionality()

        result = BaseFunctionalityFactory.getRelativePropertyFactory(
            base_factory, 
            functionality
        )

        self.assertEqual(result, RelativePropertyFactory)


if __name__ == '__main__':
    unittest.main()
