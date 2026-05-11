#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun May  3 18:59:03 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureCollection import MeasureList
from model.quantity.MeasureValue import MeasureValue


class TestMeasureList(unittest.TestCase):
    """
    The test cases for MeasureList.
    """
    # Tests for __init__()
    def test_initialization_empty(self):
        """Test creating an empty MeasureList."""
        ml = MeasureList()

        self.assertEqual(len(ml), 0)
        self.assertEqual(ml.measures, [])

    def test_initialization_with_none(self):
        """Test creating a MeasureList with None."""
        ml = MeasureList(None)

        self.assertEqual(len(ml), 0)

    def test_initialization_with_measures(self):
        """Test creating a MeasureList with measures."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        measures = [m1, m2]

        ml = MeasureList(measures)

        self.assertEqual(len(ml), 2)
        self.assertIn(m1, ml.measures)
        self.assertIn(m2, ml.measures)

    def test_initialization_removes_duplicates(self):
        """Test that duplicate measures are removed."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        measures = [m1, m2, m1]

        ml = MeasureList(measures)

        self.assertEqual(len(ml), 2)

    def test_initialization_preserves_order(self):
        """Test that original order is preserved."""
        m1 = BaseMeasure('first', MeasureValue(1))
        m2 = BaseMeasure('second', MeasureValue(2))
        m3 = BaseMeasure('third', MeasureValue(3))
        measures = [m1, m2, m3]

        ml = MeasureList(measures)

        self.assertEqual(ml[0].name, 'first')
        self.assertEqual(ml[1].name, 'second')
        self.assertEqual(ml[2].name, 'third')

    # Tests for __eq__()
    def test_equality_identical_lists(self):
        """Test equality with identical lists."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')

        ml1 = MeasureList([m1, m2])
        ml2 = MeasureList([m1, m2])

        self.assertEqual(ml1, ml2)

    def test_equality_different_lengths(self):
        """Test equality with different lengths."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')

        ml1 = MeasureList([m1])
        ml2 = MeasureList([m1, m2])

        self.assertNotEqual(ml1, ml2)

    def test_equality_different_measures(self):
        """Test equality with different measures."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('temp', MeasureValue(25), 'C')

        ml1 = MeasureList([m1])
        ml2 = MeasureList([m2])

        self.assertNotEqual(ml1, ml2)

    def test_equality_different_types(self):
        """Test equality with different type returns False."""
        ml = MeasureList([])

        self.assertNotEqual(ml, [])
        self.assertNotEqual(ml, 'not a list')

    # Tests for __getitem__()
    def test_get_item_by_index(self):
        """Test getting measure by index."""
        m1 = BaseMeasure('first', MeasureValue(1))
        m2 = BaseMeasure('second', MeasureValue(2))
        ml = MeasureList([m1, m2])

        self.assertEqual(ml[0].name, 'first')
        self.assertEqual(ml[1].name, 'second')

    def test_get_item_negative_index(self):
        """Test getting measure with negative index."""
        m1 = BaseMeasure('first', MeasureValue(1))
        m2 = BaseMeasure('second', MeasureValue(2))
        ml = MeasureList([m1, m2])

        self.assertEqual(ml[-1].name, 'second')
        self.assertEqual(ml[-2].name, 'first')

    def test_get_item_raises_index_error(self):
        """Test that out of range index raises IndexError."""
        m1 = BaseMeasure('temp', MeasureValue(37))
        ml = MeasureList([m1])

        with self.assertRaises(IndexError):
            _ = ml[10]

    # Tests for __iter__()
    def test_iteration(self):
        """Test iterating over measures."""
        m1 = BaseMeasure('first', MeasureValue(1))
        m2 = BaseMeasure('second', MeasureValue(2))
        ml = MeasureList([m1, m2])

        names = [m.name for m in ml]

        self.assertEqual(names, ['first', 'second'])

    def test_iteration_unpacking(self):
        """Test unpacking iteration."""
        m1 = BaseMeasure('temp', MeasureValue(37))
        m2 = BaseMeasure('pressure', MeasureValue(101.3))
        ml = MeasureList([m1, m2])

        count = sum(1 for _ in ml)

        self.assertEqual(count, 2)

    def test_iteration_empty_list(self):
        """Test iterating over empty list."""
        ml = MeasureList()

        measures = list(ml)

        self.assertEqual(measures, [])

    # Tests for __len__()
    def test_length_zero(self):
        """Test length of empty list."""
        ml = MeasureList()

        self.assertEqual(len(ml), 0)

    def test_length_one(self):
        """Test length with one measure."""
        m1 = BaseMeasure('temp', MeasureValue(37))
        ml = MeasureList([m1])

        self.assertEqual(len(ml), 1)

    def test_length_multiple(self):
        """Test length with multiple measures."""
        m1 = BaseMeasure('first', MeasureValue(1))
        m2 = BaseMeasure('second', MeasureValue(2))
        m3 = BaseMeasure('third', MeasureValue(3))
        ml = MeasureList([m1, m2, m3])

        self.assertEqual(len(ml), 3)

    # Tests for fromJSON()
    def test_from_json_single_measure(self):
        """Test deserialization with single measure."""
        json_str = '[{"name": "temp", "unit": "C", "value": 37}]'

        ml = MeasureList.fromJSON(json_str)

        self.assertEqual(len(ml), 1)
        self.assertEqual(ml[0].name, 'temp')
        self.assertEqual(ml[0].unit.name, 'C')

    def test_from_json_multiple_measures(self):
        """Test deserialization with multiple measures."""
        json_str = '''[
            {"name": "temp", "unit": "C", "value": 37},
            {"name": "pressure", "unit": "kPa", "value": 101.3}
        ]'''

        ml = MeasureList.fromJSON(json_str)

        self.assertEqual(len(ml), 2)
        self.assertEqual(ml[0].name, 'temp')
        self.assertEqual(ml[1].name, 'pressure')

    def test_from_json_empty_list(self):
        """Test deserialization with empty list."""
        json_str = '[]'

        ml = MeasureList.fromJSON(json_str)

        self.assertEqual(len(ml), 0)

    # Tests for toJSON()
    def test_to_json_single_measure(self):
        """Test serialization with single measure."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        ml = MeasureList([m1])

        json_str = ml.toJSON()

        self.assertIsInstance(json_str, str)
        self.assertIn('"name": "temp"', json_str)

    def test_to_json_multiple_measures(self):
        """Test serialization with multiple measures."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        ml = MeasureList([m1, m2])

        json_str = ml.toJSON()

        self.assertIsInstance(json_str, str)
        self.assertIn('"temp"', json_str)
        self.assertIn('"pressure"', json_str)

    def test_to_json_empty_list(self):
        """Test serialization with empty list."""
        ml = MeasureList()

        json_str = ml.toJSON()

        self.assertEqual(json_str, '[]')

    # Tests for round-trip serialization
    def test_to_and_from_json_round_trip(self):
        """Test that toJSON and fromJSON are inverses."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        original = MeasureList([m1, m2])

        json_str = original.toJSON()
        restored = MeasureList.fromJSON(json_str)

        self.assertEqual(original, restored)

    def test_round_trip_empty(self):
        """Test round-trip with empty list."""
        original = MeasureList()

        json_str = original.toJSON()
        restored = MeasureList.fromJSON(json_str)

        self.assertEqual(original, restored)

    # Tests for index()
    def test_index_found(self):
        """Test finding measure at known position."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        ml = MeasureList([m1, m2])

        self.assertEqual(ml.index(m1), 0)
        self.assertEqual(ml.index(m2), 1)

    def test_index_raises_value_error(self):
        """Test that searching for non-existent measure raises ValueError."""
        m1 = BaseMeasure('temp', MeasureValue(37))
        m2 = BaseMeasure('pressure', MeasureValue(101.3))
        ml = MeasureList([m1])

        with self.assertRaises(ValueError):
            _ = ml.index(m2)

    # Integration tests
    def test_complex_workflow(self):
        """Test a complete workflow with multiple operations."""
        m1 = BaseMeasure('temp', MeasureValue(37), 'C')
        m2 = BaseMeasure('pressure', MeasureValue(101.3), 'kPa')
        
        ml = MeasureList([m1, m2])
        self.assertEqual(len(ml), 2)
        
        json_str = ml.toJSON()
        restored = MeasureList.fromJSON(json_str)
        self.assertEqual(ml, restored)
        
        count = sum(1 for _ in restored)
        self.assertEqual(count, 2)


if __name__ == '__main__':
    unittest.main()
