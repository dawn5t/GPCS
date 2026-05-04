#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun May  3 19:03:58 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.experiment.GeneCollection import GeneList
from model.experiment.Gene import BaseGene


class TestGeneList(unittest.TestCase):
    """
    The test cases for GeneList.
    """
    # Tests for __init__()
    def test_initialization_empty(self):
        """Test creating an empty GeneList."""
        gl = GeneList()

        self.assertEqual(len(gl), 0)
        self.assertEqual(gl.genes, [])

    def test_initialization_with_none(self):
        """Test creating a GeneList with None."""
        gl = GeneList(None)

        self.assertEqual(len(gl), 0)

    def test_initialization_with_genes(self):
        """Test creating a GeneList with genes."""
        g1 = BaseGene(1, {2, 3})
        g2 = BaseGene(4, {5, 6})
        genes = [g1, g2]

        gl = GeneList(genes)

        self.assertEqual(len(gl), 2)
        self.assertIn(g1, gl.genes)
        self.assertIn(g2, gl.genes)

    def test_initialization_removes_duplicates(self):
        """Test that duplicate genes are removed."""
        g1 = BaseGene(1, {2, 3})
        g2 = BaseGene(4, {5, 6})
        genes = [g1, g2, g1]

        gl = GeneList(genes)

        self.assertEqual(len(gl), 2)

    def test_initialization_preserves_order(self):
        """Test that original order is preserved."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        g3 = BaseGene(5, {6})
        genes = [g1, g2, g3]

        gl = GeneList(genes)

        self.assertEqual(len(gl), 3)
        self.assertEqual(gl[0].contextID, 1)
        self.assertEqual(gl[1].contextID, 3)
        self.assertEqual(gl[2].contextID, 5)

    # Tests for __eq__()
    def test_equality_identical_lists(self):
        """Test equality with identical lists."""
        g1 = BaseGene(1, {2, 3})
        g2 = BaseGene(4, {5, 6})

        gl1 = GeneList([g1, g2])
        gl2 = GeneList([g1, g2])

        self.assertEqual(gl1, gl2)

    def test_equality_different_lengths(self):
        """Test equality with different lengths."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})

        gl1 = GeneList([g1])
        gl2 = GeneList([g1, g2])

        self.assertNotEqual(gl1, gl2)

    def test_equality_different_genes(self):
        """Test equality with different genes."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(1, {3})

        gl1 = GeneList([g1])
        gl2 = GeneList([g2])

        self.assertNotEqual(gl1, gl2)

    def test_equality_different_types(self):
        """Test equality with different type returns False."""
        gl = GeneList([])

        self.assertNotEqual(gl, [])
        self.assertNotEqual(gl, 'not a list')

    # Tests for __getitem__()
    def test_get_item_by_index(self):
        """Test getting gene by index."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        gl = GeneList([g1, g2])

        self.assertEqual(gl[0].contextID, 1)
        self.assertEqual(gl[1].contextID, 3)

    def test_get_item_negative_index(self):
        """Test getting gene with negative index."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        gl = GeneList([g1, g2])

        self.assertEqual(gl[-1].contextID, 3)
        self.assertEqual(gl[-2].contextID, 1)

    def test_get_item_raises_index_error(self):
        """Test that out of range index raises IndexError."""
        g1 = BaseGene(1, {2})
        gl = GeneList([g1])

        with self.assertRaises(IndexError):
            _ = gl[10]

    # Tests for __iter__()
    def test_iteration(self):
        """Test iterating over genes."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        gl = GeneList([g1, g2])

        count = sum(1 for _ in gl)

        self.assertEqual(count, 2)

    def test_iteration_unpacking(self):
        """Test unpacking iteration."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        gl = GeneList([g1, g2])

        genes = list(gl)

        self.assertEqual(len(genes), 2)

    def test_iteration_empty_list(self):
        """Test iterating over empty list."""
        gl = GeneList()

        genes = list(gl)

        self.assertEqual(genes, [])

    # Tests for __len__()
    def test_length_zero(self):
        """Test length of empty list."""
        gl = GeneList()

        self.assertEqual(len(gl), 0)

    def test_length_one(self):
        """Test length with one gene."""
        g1 = BaseGene(1, {2})
        gl = GeneList([g1])

        self.assertEqual(len(gl), 1)

    def test_length_multiple(self):
        """Test length with multiple genes."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        g3 = BaseGene(5, {6})
        gl = GeneList([g1, g2, g3])

        self.assertEqual(len(gl), 3)

    # Tests for index()
    def test_index_found(self):
        """Test finding gene at known position."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        gl = GeneList([g1, g2])

        self.assertEqual(gl.index(g1), 0)
        self.assertEqual(gl.index(g2), 1)

    def test_index_raises_value_error(self):
        """Test that searching for non-existent gene raises ValueError."""
        g1 = BaseGene(1, {2})
        g2 = BaseGene(3, {4})
        gl = GeneList([g1])

        with self.assertRaises(ValueError):
            _ = gl.index(g2)

    # Integration tests
    def test_complex_workflow(self):
        """Test a complete workflow with multiple operations."""
        g1 = BaseGene(1, {2, 3})
        g2 = BaseGene(4, {5, 6})
        
        gl = GeneList([g1, g2])
        self.assertEqual(len(gl), 2)
        
        # Iterate and verify
        count = sum(1 for _ in gl)
        self.assertEqual(count, 2)
        
        # Access by index
        self.assertIn(g1, gl.genes)
        
        # Find index
        idx = gl.index(g1)
        self.assertEqual(idx, 0)


if __name__ == '__main__':
    unittest.main()
