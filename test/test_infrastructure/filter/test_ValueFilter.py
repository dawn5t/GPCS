#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:20:28 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.filter.ValueFilter import \
    EqualityFilter, InequalityFilter, GtFilter, LtFilter, GeFilter, LeFilter, \
    InclusionFilter, SubstringFilter, LeGeRangeFilter, LtGtRangeFilter, \
    LeGtRangeFilter, LtGeRangeFilter, ValueFilterClause, CompoundValueFilter
from infrastructure.filter.FilterException import FilterNameInvalidException


class TestEqualityFilter(unittest.TestCase):
    """
    The test cases for EqualityFilter.
    """
    def setUp(self) -> None:
        self.filter = EqualityFilter('target', 'expected')

    def test_evaluate_match(self):
        """Test evaluation with matching value."""
        result = self.filter.evaluate('expected')
        
        self.assertTrue(result)
    
    def test_evaluate_no_match(self):
        """Test evaluation with non-matching value."""
        result = self.filter.evaluate('other')
        
        self.assertFalse(result)
    
    def test_evaluate_none_value(self):
        """Test evaluation with None value."""
        result = self.filter.evaluate(None)
        
        self.assertFalse(result)
    
    def test_evaluate_integer_match(self):
        """Test evaluation with matching integer."""
        filter_int = EqualityFilter('count', 42)
        result = filter_int.evaluate(42)
        
        self.assertTrue(result)
    
    def test_evaluate_float_match(self):
        """Test evaluation with matching float."""
        filter_float = EqualityFilter('value', 3.14)
        result = filter_float.evaluate(3.14)
        
        self.assertTrue(result)

    def test_evaluateMultiple_all_match(self):
        """Test multiple evaluation with all matching values."""
        results = self.filter.evaluateMultiple(['expected'] * 3)
        
        self.assertEqual(results, [True] * 3)
    
    def test_evaluateMixed_values(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple(['expected', 'other', 
                                                None, 'expected'])
        
        self.assertEqual(results, [True, False, False, True])
    
    def test_evaluateMultiple_empty_list(self):
        """Test multiple evaluation with empty list."""
        results = self.filter.evaluateMultiple([])
        
        self.assertEqual(results, [])

    def test_matchAny_true(self):
        """Test matchAny with at least one match."""
        result = self.filter.matchAny(['other', 'expected', None])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny with no matches."""
        result = self.filter.matchAny(['other1', 'other2', None])
        
        self.assertFalse(result)
    
    def test_matchAny_empty_list(self):
        """Test matchAny with empty list."""
        result = self.filter.matchAny([])
        
        self.assertFalse(result)

class TestInequalityFilter(unittest.TestCase):
    """
    The test cases for InequalityFilter.
    """
    def setUp(self) -> None:
        self.filter = InequalityFilter('target', 'excluded')

    def test_evaluate_match(self):
        """Test evaluation with non-equal value."""
        result = self.filter.evaluate('different')
        
        self.assertTrue(result)
    
    def test_evaluate_no_match(self):
        """Test evaluation with equal value."""
        result = self.filter.evaluate('excluded')
        
        self.assertFalse(result)

    def test_evaluateMultiple_all_match(self):
        """Test multiple evaluation where all differ."""
        results = self.filter.evaluateMultiple(['a', 'b', 'c'])
        
        self.assertEqual(results, [True, True, True])
    
    def test_evaluateMixed_values(self):
        """Test multiple evaluation with some equals."""
        results = self.filter.evaluateMultiple(['a', 'excluded', None, 'x'])
        
        self.assertEqual(results, [True, False, True, True])

    def test_matchAny_true(self):
        """Test matchAny when at least one differs."""
        result = self.filter.matchAny(['excluded', 'different'])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all are excluded."""
        result = self.filter.matchAny(['excluded', 'excluded'])
        
        self.assertFalse(result)

class TestGtFilter(unittest.TestCase):
    """
    The test cases for GtFilter.
    """
    def setUp(self) -> None:
        self.filter = GtFilter('value', 10)

    def test_evaluate_true(self):
        """Test evaluation with greater value."""
        result = self.filter.evaluate(15)
        
        self.assertTrue(result)
    
    def test_evaluate_false(self):
        """Test evaluation with smaller value."""
        result = self.filter.evaluate(5)
        
        self.assertFalse(result)
    
    def test_evaluate_equal(self):
        """Test evaluation with equal value."""
        result = self.filter.evaluate(10)
        
        self.assertFalse(result)
    
    def test_evaluate_none(self):
        """Test evaluation with None value."""
        result = self.filter.evaluate(None)
        
        self.assertFalse(result)

    def test_evaluateMultiple_numeric(self):
        """Test multiple evaluation with numeric values."""
        results = self.filter.evaluateMultiple([5, 10, 15, 20])
        
        self.assertEqual(results, [False, False, True, True])

    def test_matchAny_true(self):
        """Test matchAny with at least one greater value."""
        result = self.filter.matchAny([1, 2, 15])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all values are not greater."""
        result = self.filter.matchAny([1, 5, 10])
        
        self.assertFalse(result)

class TestLtFilter(unittest.TestCase):
    """
    The test cases for LtFilter.
    """
    def setUp(self) -> None:
        self.filter = LtFilter('value', 10)

    def test_evaluate_true(self):
        """Test evaluation with smaller value."""
        result = self.filter.evaluate(5)
        
        self.assertTrue(result)
    
    def test_evaluate_false(self):
        """Test evaluation with greater value."""
        result = self.filter.evaluate(15)
        
        self.assertFalse(result)
    
    def test_evaluate_equal(self):
        """Test evaluation with equal value."""
        result = self.filter.evaluate(10)
        
        self.assertFalse(result)

    def test_evaluateMultiple_numeric(self):
        """Test multiple evaluation with numeric values."""
        results = self.filter.evaluateMultiple([5, 8, 10, 15])
        
        self.assertEqual(results, [True, True, False, False])

    def test_matchAny_true(self):
        """Test matchAny with at least one smaller value."""
        result = self.filter.matchAny([15, 20, 5])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all values are not smaller."""
        result = self.filter.matchAny([10, 15, 20])
        
        self.assertFalse(result)

class TestGeFilter(unittest.TestCase):
    """
    The test cases for GeFilter.
    """
    def setUp(self) -> None:
        self.filter = GeFilter('value', 10)

    def test_evaluate_greater(self):
        """Test evaluation with greater value."""
        result = self.filter.evaluate(15)
        
        self.assertTrue(result)
    
    def test_evaluate_equal(self):
        """Test evaluation with equal value."""
        result = self.filter.evaluate(10)
        
        self.assertTrue(result)
    
    def test_evaluate_smaller(self):
        """Test evaluation with smaller value."""
        result = self.filter.evaluate(5)
        
        self.assertFalse(result)

    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([5, 10, 15])
        
        self.assertEqual(results, [False, True, True])

    def test_matchAny_true(self):
        """Test matchAny with at least one valid value."""
        result = self.filter.matchAny([1, 2, 10])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all values are invalid."""
        result = self.filter.matchAny([1, 5, 9])
        
        self.assertFalse(result)

class TestLeFilter(unittest.TestCase):
    """
    The test cases for LeFilter.
    """
    def setUp(self) -> None:
        self.filter = LeFilter('value', 10)

    def test_evaluate_smaller(self):
        """Test evaluation with smaller value."""
        result = self.filter.evaluate(5)
        
        self.assertTrue(result)
    
    def test_evaluate_equal(self):
        """Test evaluation with equal value."""
        result = self.filter.evaluate(10)
        
        self.assertTrue(result)
    
    def test_evaluate_greater(self):
        """Test evaluation with greater value."""
        result = self.filter.evaluate(15)
        
        self.assertFalse(result)

    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([5, 10, 15])
        
        self.assertEqual(results, [True, True, False])

    def test_matchAny_true(self):
        """Test matchAny with at least one valid value."""
        result = self.filter.matchAny([15, 20, 5])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all values are invalid."""
        result = self.filter.matchAny([11, 15, 20])
        
        self.assertFalse(result)

class TestInclusionFilter(unittest.TestCase):
    """
    The test cases for InclusionFilter.
    """
    def setUp(self) -> None:
        self.filter = InclusionFilter('items', 'a')

    def test_evaluate_included(self):
        """Test evaluation with included value."""
        result = self.filter.evaluate(['a', 'b', 'c'])
        
        self.assertTrue(result)
    
    def test_evaluate_not_included(self):
        """Test evaluation with not included value."""
        result = self.filter.evaluate('d')
        
        self.assertFalse(result)
    
    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([['a', 'x'], ['b', 'y'], [1]])
        
        self.assertEqual(results, [True, False, False])

    def test_matchAny_true(self):
        """Test matchAny with at least one included value."""
        result = self.filter.matchAny([['x', 'y'], ['a']])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when no values are included."""
        result = self.filter.matchAny([['x'], ['y', 'z']])
        
        self.assertFalse(result)

class TestSubstringFilter(unittest.TestCase):
    """
    The test cases for SubstringFilter.
    """
    def setUp(self) -> None:
        self.filter = SubstringFilter('text', 'hello')

    def test_evaluate_case_insensitive_match(self):
        """Test evaluation with case-insensitive match."""
        result = self.filter.evaluate('Say HELLO to me')
        
        self.assertTrue(result)
    
    def test_evaluate_case_sensitive_match(self):
        """Test exact case match."""
        result = self.filter.evaluate('hello world')
        
        self.assertTrue(result)
    
    def test_evaluate_no_match(self):
        """Test evaluation without substring."""
        result = self.filter.evaluate('goodbye world')
        
        self.assertFalse(result)
    
    def test_evaluate_non_string_value(self):
        """Test evaluation with non-string value."""
        with self.assertRaises(AttributeError) as context:
            self.filter.evaluate(12345)
        self.assertEqual(context.exception.obj, 12345)
    
    def test_matchAny_false(self):
        """Test matchAny when no strings contain substring."""
        result = self.filter.matchAny(['goodbye', 'world'])
        
        self.assertFalse(result)

class TestLeGeRangeFilter(unittest.TestCase):
    """
    The test cases for LeGeRangeFilter (closed range []).
    """
    def setUp(self) -> None:
        self.filter = LeGeRangeFilter('value', 10, 20)

    def test_evaluate_in_range(self):
        """Test evaluation with value in range."""
        result = self.filter.evaluate(15)
        
        self.assertTrue(result)
    
    def test_evaluate_lower_bound(self):
        """Test evaluation at lower bound (inclusive)."""
        result = self.filter.evaluate(10)
        
        self.assertTrue(result)
    
    def test_evaluate_upper_bound(self):
        """Test evaluation at upper bound (inclusive)."""
        result = self.filter.evaluate(20)
        
        self.assertTrue(result)
    
    def test_evaluate_below_range(self):
        """Test evaluation below range."""
        result = self.filter.evaluate(5)
        
        self.assertFalse(result)
    
    def test_evaluate_above_range(self):
        """Test evaluation above range."""
        result = self.filter.evaluate(25)
        
        self.assertFalse(result)

    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([5, 10, 15, 20, 25])
        
        self.assertEqual(results, [False, True, True, True, False])

    def test_matchAny_true(self):
        """Test matchAny with at least one in range."""
        result = self.filter.matchAny([5, 6, 15])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all out of range."""
        result = self.filter.matchAny([1, 2, -5])
        
        self.assertFalse(result)

class TestLtGtRangeFilter(unittest.TestCase):
    """
    The test cases for LtGtRangeFilter (open range ()).
    """
    def setUp(self) -> None:
        self.filter = LtGtRangeFilter('value', 10, 20)

    def test_evaluate_in_range(self):
        """Test evaluation with value in range."""
        result = self.filter.evaluate(15)
        
        self.assertTrue(result)
    
    def test_evaluate_lower_bound_excluded(self):
        """Test evaluation at lower bound (excluded)."""
        result = self.filter.evaluate(10)
        
        self.assertFalse(result)
    
    def test_evaluate_upper_bound_excluded(self):
        """Test evaluation at upper bound (excluded)."""
        result = self.filter.evaluate(20)
        
        self.assertFalse(result)

    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([10, 11, 15, 19, 20])
        
        self.assertEqual(results, [False, True, True, True, False])

    def test_matchAny_true(self):
        """Test matchAny with at least one in range."""
        result = self.filter.matchAny([10, 8, 15])
        
        self.assertTrue(result)
    
    def test_matchAny_false(self):
        """Test matchAny when all out of range."""
        result = self.filter.matchAny([1, 9, 10])
        
        self.assertFalse(result)

class TestLtGeRangeFilter(unittest.TestCase):
    """
    The test cases for LtGeRangeFilter (left-open right-closed range ()).
    """
    def setUp(self) -> None:
        self.filter = LtGeRangeFilter('value', 10, 20)

    def test_evaluate_in_range(self):
        """Test evaluation with value in range."""
        result = self.filter.evaluate(15)
        
        self.assertTrue(result)
    
    def test_evaluate_lower_bound_excluded(self):
        """Test evaluation at lower bound (excluded)."""
        result = self.filter.evaluate(10)
        
        self.assertFalse(result)
    
    def test_evaluate_upper_bound_included(self):
        """Test evaluation at upper bound (included)."""
        result = self.filter.evaluate(20)
        
        self.assertTrue(result)

    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([10, 11, 15, 20])
        
        self.assertEqual(results, [False, True, True, True])

class TestLeGtRangeFilter(unittest.TestCase):
    """
    The test cases for LeGtRangeFilter (left-closed right-open range []).
    """
    def setUp(self) -> None:
        self.filter = LeGtRangeFilter('value', 10, 20)

    def test_evaluate_in_range(self):
        """Test evaluation with value in range."""
        result = self.filter.evaluate(15)
        
        self.assertTrue(result)
    
    def test_evaluate_lower_bound_included(self):
        """Test evaluation at lower bound (included)."""
        result = self.filter.evaluate(10)
        
        self.assertTrue(result)
    
    def test_evaluate_upper_bound_excluded(self):
        """Test evaluation at upper bound (excluded)."""
        result = self.filter.evaluate(20)
        
        self.assertFalse(result)

    def test_evaluateMultiple_mixed(self):
        """Test multiple evaluation with mixed values."""
        results = self.filter.evaluateMultiple([10, 15, 19, 20])
        
        self.assertEqual(results, [True, True, True, False])

class TestValueFilterClause(unittest.TestCase):
    """
    The test cases for ValueFilterClause.
    """
    def setUp(self) -> None:
        # Create a clause with one criterion
        self.criterion1 = EqualityFilter('name', 'Alice')
        self.clause = ValueFilterClause([self.criterion1])
        
        # Create names list matching the criterion
        self.names = ['name', 'age', 'score']

    def test_evaluate_single_criterion_match(self):
        """Test evaluation with single matching criterion."""
        values = ('Alice', 25, 90)
        result = self.clause.evaluate(self.names, values)
        
        self.assertTrue(result)
    
    def test_evaluate_single_criterion_no_match(self):
        """Test evaluation with single non-matching criterion."""
        values = ('Bob', 30, 85)
        result = self.clause.evaluate(self.names, values)
        
        self.assertFalse(result)
    
    def test_evaluate_multiple_criteria_OR(self):
        """Test evaluation with multiple criteria (OR logic)."""
        criterion2 = EqualityFilter('age', 25)
        clause = ValueFilterClause([self.criterion1, criterion2])
        
        # Match first criterion
        values1 = ('Alice', 30, 90)
        self.assertTrue(clause.evaluate(self.names, values1))
        
        # Match second criterion
        values2 = ('Bob', 25, 85)
        self.assertTrue(clause.evaluate(self.names, values2))
        
        # No match
        values3 = ('Charlie', 40, 70)
        self.assertFalse(clause.evaluate(self.names, values3))
    
    def test_evaluate_invalid_name_raises_exception(self):
        """Test evaluation with invalid name raises exception."""
        criterion_invalid = EqualityFilter('unknown_field', 'value')
        clause = ValueFilterClause([criterion_invalid])
        
        values = ('Alice', 25, 90)
        with self.assertRaises(FilterNameInvalidException):
            clause.evaluate(self.names, values)
    
    def test_evaluate_multiple_empty_criteria(self):
        """Test evaluation with empty criteria returns True."""
        empty_clause = ValueFilterClause([])
        values = ('Alice', 25, 90)
        
        result = empty_clause.evaluate(self.names, values)
        
        self.assertTrue(result)

    def test_evaluateMultiple_multiple_rows(self):
        """Test multiple evaluation across rows."""
        criterion1 = EqualityFilter('name', 'Alice')
        criterion2 = GtFilter('age', 30)
        clause = ValueFilterClause([criterion1, criterion2])
        
        names = ['name', 'age']
        values_lists = (
            ['Alice', 'Bob', 'Charlie'],
            [25, 40, 20]
        )
        
        results = clause.evaluateMultiple(names, values_lists)
        
        # Row 0: Alice -> True (matches name)
        # Row 1: Bob, 40 > 30 -> True (matches age)
        # Row 2: Charlie -> False
        self.assertEqual(results, [True, True, False])

    def test_evaluateMultiple_empty_values(self):
        """Test multiple evaluation with empty values."""
        values_lists = ([], [])
        
        results = self.clause.evaluateMultiple(self.names, values_lists)
        
        self.assertEqual(results, [])

    def test_matchAny_single_row(self):
        """Test matchAny across values in a row."""
        criterion = EqualityFilter('name', 'Alice')
        clause = ValueFilterClause([criterion])
        
        names = ['name']
        value_lists = (['Bob', 'Charlie', 'Alice'],)
        
        result = clause.matchAny(names, value_lists)
        
        self.assertTrue(result)
    
    def test_matchAll_no_match(self):
        """Test matchAny when no values match."""
        criterion = EqualityFilter('name', 'Unknown')
        clause = ValueFilterClause([criterion])
        
        names = ['name']
        value_lists = (['Alice', 'Bob', 'Charlie'],)
        
        result = clause.matchAny(names, value_lists)
        
        self.assertFalse(result)

    def test_names_method(self):
        """Test that names method returns correct list."""
        criterion2 = GtFilter('age', 30)
        clause = ValueFilterClause([self.criterion1, criterion2])
        
        names_list = clause.names()
        
        self.assertIn('name', names_list)
        self.assertIn('age', names_list)

class TestCompoundValueFilter(unittest.TestCase):
    """
    The test cases for CompoundValueFilter.
    """
    def setUp(self) -> None:
        # Create two clauses for conjunctive filtering
        clause1 = ValueFilterClause([EqualityFilter('name', 'Alice')])
        clause2 = ValueFilterClause([GtFilter('age', 20)])
        
        self.compound_filter = CompoundValueFilter([clause1, clause2])
        self.names = ['name', 'age']

    def test_evaluate_all_clauses_match(self):
        """Test evaluation when all clauses match."""
        values = ('Alice', 25)
        result = self.compound_filter.evaluate(self.names, values)
        
        self.assertTrue(result)
    
    def test_evaluate_one_clause_no_match(self):
        """Test evaluation when one clause doesn't match."""
        values = ('Bob', 25)
        result = self.compound_filter.evaluate(self.names, values)
        
        self.assertFalse(result)
    
    def test_evaluate_empty_clauses_returns_true(self):
        """Test evaluation with empty clauses returns True."""
        empty_compound = CompoundValueFilter([])
        values = ('Alice', 25)
        
        result = empty_compound.evaluate(self.names, values)
        
        self.assertTrue(result)

    def test_evaluateMultiple_multiple_rows(self):
        """Test multiple evaluation across rows."""
        names = ['name', 'age']
        value_lists = (
            ['Alice', 'Bob', 'Charlie', 'Alice'],
            [25, 18, 30, 15]
        )
        
        results = self.compound_filter.evaluateMultiple(names, value_lists)
        
        # Row 0: Alice AND 25>20 -> True
        # Row 1: Bob (!= Alice) -> False
        # Row 2: Charlie (!= Alice) -> False  
        # Row 3: Alice BUT 15<=20 -> False
        self.assertEqual(results, [True, False, False, False])

    def test_evaluateMultiple_empty_values(self):
        """Test multiple evaluation with empty values."""
        value_lists = ([], [])
        
        results = self.compound_filter.evaluateMultiple(self.names, value_lists)
        
        self.assertEqual(results, [])

    def test_matchAny_all_clauses_have_matches(self):
        """Test matchAny when all clauses have at least one match."""
        names = ['name', 'age']
        value_lists = (
            ['Bob', 'Alice'],  # Clause1 can match
            [25, 30]           # Clause2 can match
        )
        
        result = self.compound_filter.matchAny(names, value_lists)
        
        self.assertTrue(result)
    
    def test_matchAny_one_clause_has_no_match(self):
        """Test matchAny when one clause has no matches."""
        names = ['name', 'age']
        value_lists = (
            ['Bob', 'Charlie'],  # Neither is Alice
            [25, 30]             # Both > 20
        )
        
        result = self.compound_filter.matchAny(names, value_lists)
        
        self.assertFalse(result)

    def test_matchAll_empty_values(self):
        """Test matchAny with empty values."""
        value_lists = ([], [])
        
        result = self.compound_filter.matchAny(self.names, value_lists)
        
        self.assertFalse(result)

    def test_names_method_returns_all_criteria_names(self):
        """Test names method returns all criterion names from all clauses."""
        # Recreate clause1 and clause2 like in setUp
        clause1 = ValueFilterClause([EqualityFilter('name', 'Alice')])
        clause2 = ValueFilterClause([GtFilter('age', 20)])
        clause3 = ValueFilterClause([LeFilter('score', 100)])
        compound = CompoundValueFilter([clause1, clause2, clause3])
        
        names_list = compound.names()
        
        self.assertIn('name', names_list)
        self.assertIn('age', names_list)
        self.assertEqual(len(names_list), 3)


if __name__ == '__main__':
    unittest.main()
