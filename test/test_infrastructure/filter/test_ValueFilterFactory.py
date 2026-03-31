#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:20:28 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.filter.ValueFilterFactory import \
    BinaryFilterFactory, TernaryFilterFactory, CompoundValueFilterFactory
from infrastructure.filter.ValueFilter import \
    EqualityFilter, InequalityFilter, GtFilter, LtFilter, GeFilter, LeFilter, \
    InclusionFilter, SubstringFilter, LeGeRangeFilter, LtGtRangeFilter, \
    LeGtRangeFilter, LtGeRangeFilter


class TestBinaryFilterFactory(unittest.TestCase):
    """
    The test cases for BinaryFilterFactory.
    """
    def test_createFromSymbol_equality(self):
        """Test creating EqualityFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('name', '=', 'Alice')
        
        self.assertIsInstance(filter_obj, EqualityFilter)
        self.assertEqual(filter_obj.name, 'name')
        self.assertEqual(filter_obj.value, 'Alice')
    
    def test_createFromSymbol_inequality(self):
        """Test creating InequalityFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('status', '!=', 
                                                          'inactive')
        
        self.assertIsInstance(filter_obj, InequalityFilter)
        self.assertEqual(filter_obj.name, 'status')
        self.assertEqual(filter_obj.value, 'inactive')
    
    def test_createFromSymbol_gt(self):
        """Test creating GtFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('age', '>', 18)
        
        self.assertIsInstance(filter_obj, GtFilter)
        self.assertEqual(filter_obj.name, 'age')
        self.assertEqual(filter_obj.value, 18)
    
    def test_createFromSymbol_lt(self):
        """Test creating LtFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('score', '<', 60)
        
        self.assertIsInstance(filter_obj, LtFilter)
        self.assertEqual(filter_obj.name, 'score')
        self.assertEqual(filter_obj.value, 60)
    
    def test_createFromSymbol_ge(self):
        """Test creating GeFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('price', '>=', 100)
        
        self.assertIsInstance(filter_obj, GeFilter)
        self.assertEqual(filter_obj.name, 'price')
        self.assertEqual(filter_obj.value, 100)
    
    def test_createFromSymbol_le(self):
        """Test creating LeFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('count', '<=', 50)
        
        self.assertIsInstance(filter_obj, LeFilter)
        self.assertEqual(filter_obj.name, 'count')
        self.assertEqual(filter_obj.value, 50)
    
    def test_createFromSymbol_inclusion(self):
        """Test creating InclusionFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('category', '@', 
                                                          ['A', 'B'])
        
        self.assertIsInstance(filter_obj, InclusionFilter)
        self.assertEqual(filter_obj.name, 'category')
        self.assertEqual(filter_obj.value, ['A', 'B'])
    
    def test_createFromSymbol_substring(self):
        """Test creating SubstringFilter from symbol."""
        filter_obj = BinaryFilterFactory.createFromSymbol('text', '#', 'hello')
        
        self.assertIsInstance(filter_obj, SubstringFilter)
        self.assertEqual(filter_obj.name, 'text')
        self.assertEqual(filter_obj.value, 'hello')

class TestTernaryFilterFactory(unittest.TestCase):
    """
    The test cases for TernaryFilterFactory.
    """
    def test_createFromBinaryFilters_le_ge(self):
        """Test creating LeGeRangeFilter from Ge and Le filters."""
        ge_filter = GeFilter('value', 10)
        le_filter = LeFilter('value', 20)
        
        result = TernaryFilterFactory.createFromBinaryFilters([ge_filter, 
                                                               le_filter])
        
        self.assertIsInstance(result, LeGeRangeFilter)
        self.assertEqual(result.name, 'value')
    
    def test_createFromBinaryFilters_le_gt(self):
        """Test creating LeGtRangeFilter from Ge and Lt filters."""
        ge_filter = GeFilter('score', 60)
        lt_filter = LtFilter('score', 100)
        
        result = TernaryFilterFactory.createFromBinaryFilters([ge_filter, 
                                                               lt_filter])
        
        self.assertIsInstance(result, LeGtRangeFilter)
        self.assertEqual(result.name, 'score')
    
    def test_createFromBinaryFilters_lt_ge(self):
        """Test creating LtGeRangeFilter from Gt and Le filters."""
        gt_filter = GtFilter('age', 18)
        le_filter = LeFilter('age', 65)
        
        result = TernaryFilterFactory.createFromBinaryFilters([gt_filter, 
                                                               le_filter])
        
        self.assertIsInstance(result, LtGeRangeFilter)
        self.assertEqual(result.name, 'age')
    
    def test_createFromBinaryFilters_lt_gt(self):
        """Test creating LtGtRangeFilter from Gt and Lt filters."""
        gt_filter = GtFilter('temp', 0)
        lt_filter = LtFilter('temp', 100)
        
        result = TernaryFilterFactory.createFromBinaryFilters([gt_filter, 
                                                               lt_filter])
        
        self.assertIsInstance(result, LtGtRangeFilter)
        self.assertEqual(result.name, 'temp')
    
    def test_createFromBinaryFilters_single_filter_returns_none(self):
        """Test that single filter returns None."""
        ge_filter = GeFilter('value', 10)
        
        result = TernaryFilterFactory.createFromBinaryFilters([ge_filter])
        
        self.assertIsNone(result)
    
    def test_createFromBinaryFilters_different_names_returns_none(self):
        """Test that filters with different names returns None."""
        ge_filter1 = GeFilter('value', 10)
        le_filter2 = LeFilter('other_value', 20)
        
        result = TernaryFilterFactory.createFromBinaryFilters([ge_filter1, 
                                                               le_filter2])
        
        self.assertIsNone(result)
    
    def test_createFromBinaryFilters_incompatible_filters_returns_none(self):
        """Test that incompatible filters returns None."""
        gt_filter = GtFilter('age', 18)
        eq_filter = EqualityFilter('age', 25)
        
        result = TernaryFilterFactory.createFromBinaryFilters([gt_filter, 
                                                               eq_filter])
        
        self.assertIsNone(result)
    
    def test_createFromBinaryFilters_empty_list_returns_none(self):
        """Test that empty list returns None."""
        result = TernaryFilterFactory.createFromBinaryFilters([])
        
        self.assertIsNone(result)

class TestCompoundValueFilterFactory(unittest.TestCase):
    """
    The test cases for CompoundValueFilterFactory.
    """
    def test_createFromFilters_single_clause(self):
        """Test creating compound filter with single filter."""
        filters = [('name', '=', 'Alice')]
        
        result = CompoundValueFilterFactory.createFromFilters(filters)
        
        self.assertIsNotNone(result)
    
    def test_createFromFilters_multiple_clauses(self):
        """Test creating compound filter with multiple clauses."""
        filters = [
            ('name', '=', 'Alice'),
            ('age', '>', 18)
        ]
        
        result = CompoundValueFilterFactory.createFromFilters(filters)
        
        self.assertIsNotNone(result)
    
    def test_createFromFilters_merged_range(self):
        """Test merging range filters from multiple binary filters."""
        filters = [
            ('score', '>=', 60),
            ('score', '<=', 100)
        ]
        
        result = CompoundValueFilterFactory.createFromFilters(filters)
        
        self.assertIsNotNone(result)
    
    def test_createFromFilters_mixed_types(self):
        """Test creating compound filter with mixed filter types."""
        filters = [
            ('name', '=', 'Bob'),
            ('age', '>=', 20),
            ('age', '<=', 30)
        ]
        
        result = CompoundValueFilterFactory.createFromFilters(filters)
        
        self.assertIsNotNone(result)


if __name__ == '__main__':
    unittest.main()
