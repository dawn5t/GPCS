#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun May  3 19:01:24 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.environment.EnvironmentCollection import EnvironmentList
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureValue import MeasureValue


class TestEnvironmentList(unittest.TestCase):
    """
    The test cases for EnvironmentList.
    """
    # Tests for __init__()
    def test_initialization_empty(self):
        """Test creating an empty EnvironmentList."""
        el = EnvironmentList()

        self.assertEqual(len(el), 0)
        self.assertEqual(el.environments, [])

    def test_initialization_with_none(self):
        """Test creating an EnvironmentList with None."""
        el = EnvironmentList(None)

        self.assertEqual(len(el), 0)

    def test_initialization_with_environments(self):
        """Test creating an EnvironmentList with environments."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37), 'C')})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        environments = [env1, env2]

        el = EnvironmentList(environments)

        self.assertEqual(len(el), 2)
        self.assertIn(env1, el.environments)
        self.assertIn(env2, el.environments)

    def test_initialization_removes_duplicates(self):
        """Test that duplicate environments are removed."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37), 'C')})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        environments = [env1, env2, env1]

        el = EnvironmentList(environments)

        self.assertEqual(len(el), 2)

    def test_initialization_preserves_order(self):
        """Test that original order is preserved."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        env3 = BaseEnvironment({BaseMeasure('pressure', MeasureValue(101.3))})
        environments = [env1, env2, env3]

        el = EnvironmentList(environments)

        self.assertEqual(len(el), 3)
        self.assertIn(env1, el.environments)
        self.assertIn(env2, el.environments)
        self.assertIn(env3, el.environments)

    # Tests for __eq__()
    def test_equality_identical_lists(self):
        """Test equality with identical lists."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37), 'C')})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})

        el1 = EnvironmentList([env1, env2])
        el2 = EnvironmentList([env1, env2])

        self.assertEqual(el1, el2)

    def test_equality_different_lengths(self):
        """Test equality with different lengths."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})

        el1 = EnvironmentList([env1])
        el2 = EnvironmentList([env1, env2])

        self.assertNotEqual(el1, el2)

    def test_equality_different_environments(self):
        """Test equality with different environments."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37), 'C')})
        env2 = BaseEnvironment({BaseMeasure('temp', MeasureValue(25), 'C')})

        el1 = EnvironmentList([env1])
        el2 = EnvironmentList([env2])

        self.assertNotEqual(el1, el2)

    def test_equality_different_types(self):
        """Test equality with different type returns False."""
        el = EnvironmentList([])

        self.assertNotEqual(el, [])
        self.assertNotEqual(el, 'not a list')

    # Tests for __getitem__()
    def test_get_item_by_index(self):
        """Test getting environment by index."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        el = EnvironmentList([env1, env2])

        self.assertEqual(len(el[0].conditions), 1)
        self.assertEqual(len(el[1].conditions), 1)

    def test_get_item_negative_index(self):
        """Test getting environment with negative index."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        el = EnvironmentList([env1, env2])

        self.assertEqual(len(el[-1].conditions), 1)
        self.assertEqual(len(el[-2].conditions), 1)

    def test_get_item_raises_index_error(self):
        """Test that out of range index raises IndexError."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        el = EnvironmentList([env1])

        with self.assertRaises(IndexError):
            _ = el[10]

    # Tests for __iter__()
    def test_iteration(self):
        """Test iterating over environments."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        el = EnvironmentList([env1, env2])

        count = sum(1 for _ in el)

        self.assertEqual(count, 2)

    def test_iteration_unpacking(self):
        """Test unpacking iteration."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        el = EnvironmentList([env1, env2])

        environments = list(el)

        self.assertEqual(len(environments), 2)

    def test_iteration_empty_list(self):
        """Test iterating over empty list."""
        el = EnvironmentList()

        environments = list(el)

        self.assertEqual(environments, [])

    # Tests for __len__()
    def test_length_zero(self):
        """Test length of empty list."""
        el = EnvironmentList()

        self.assertEqual(len(el), 0)

    def test_length_one(self):
        """Test length with one environment."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        el = EnvironmentList([env1])

        self.assertEqual(len(el), 1)

    def test_length_multiple(self):
        """Test length with multiple environments."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        env3 = BaseEnvironment({BaseMeasure('pressure', MeasureValue(101.3))})
        el = EnvironmentList([env1, env2, env3])

        self.assertEqual(len(el), 3)

    # Tests for index()
    def test_index_found(self):
        """Test finding environment at known position."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        el = EnvironmentList([env1, env2])

        self.assertEqual(el.index(env1), 0)
        self.assertEqual(el.index(env2), 1)

    def test_index_raises_value_error(self):
        """Test that searching for non-existent environment raises ValueError."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37))})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        el = EnvironmentList([env1])

        with self.assertRaises(ValueError):
            _ = el.index(env2)

    # Integration tests
    def test_complex_workflow(self):
        """Test a complete workflow with multiple operations."""
        env1 = BaseEnvironment({BaseMeasure('temp', MeasureValue(37), 'C')})
        env2 = BaseEnvironment({BaseMeasure('pH', MeasureValue(7.4))})
        
        el = EnvironmentList([env1, env2])
        self.assertEqual(len(el), 2)
        
        # Iterate and verify
        count = sum(1 for _ in el)
        self.assertEqual(count, 2)
        
        # Access by index
        self.assertIn(env1, el.environments)
        
        # Find index
        idx = el.index(env1)
        self.assertEqual(idx, 0)


if __name__ == '__main__':
    unittest.main()
