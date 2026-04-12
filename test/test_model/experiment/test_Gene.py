#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Apr  8 11:42:41 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.experiment.Gene import BaseGene


class TestBaseGene(unittest.TestCase):
    """
    The test cases for BaseGene.
    """
    # Tests for BaseGene.__init__()
    def test_initialization_minimal(self):
        """Test creating a gene with required parameters."""
        gene = BaseGene(1, {10, 20})
        
        self.assertEqual(gene.contextID, 1)
        self.assertEqual(gene.partIDs, {10, 20})
    
    def test_initialization_with_empty_parts(self):
        """Test creating a gene with empty partIDs set."""
        gene = BaseGene(1, set())
        
        self.assertEqual(gene.contextID, 1)
        self.assertEqual(gene.partIDs, set())
    
    def test_initialization_with_single_part(self):
        """Test creating a gene with single partID."""
        gene = BaseGene(2, {1})
        
        self.assertEqual(gene.contextID, 2)
        self.assertEqual(gene.partIDs, {1})
    
    def test_initialization_with_multiple_parts(self):
        """Test creating a gene with multiple partIDs."""
        gene = BaseGene(3, {10, 20, 30, 40})
        
        self.assertEqual(gene.contextID, 3)
        self.assertEqual(gene.partIDs, {10, 20, 30, 40})
    
    # Tests for BaseGene.__eq__()
    def test_equality_same_gene(self):
        """Test equality between identical genes."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(1, {10, 20})
        
        self.assertEqual(gene1, gene2)
    
    def test_equality_different_context_id(self):
        """Test inequality when contextID differs."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(2, {10, 20})
        
        self.assertNotEqual(gene1, gene2)
    
    def test_equality_different_part_ids(self):
        """Test inequality when partIDs differs."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(1, {10, 30})
        
        self.assertNotEqual(gene1, gene2)
    
    def test_equality_different_part_ids_subset(self):
        """Test inequality when partIDs is a subset."""
        gene1 = BaseGene(1, {10, 20, 30})
        gene2 = BaseGene(1, {10, 20})
        
        self.assertNotEqual(gene1, gene2)
    
    def test_equality_empty_parts(self):
        """Test equality with empty partIDs."""
        gene1 = BaseGene(1, set())
        gene2 = BaseGene(1, set())
        
        self.assertEqual(gene1, gene2)
    
    def test_equality_not_base_gene(self):
        """Test inequality with non-BaseGene object."""
        gene = BaseGene(1, {10})
        
        self.assertNotEqual(gene, 123)
        self.assertNotEqual(gene, 'string')
        self.assertNotEqual(gene, None)
    
    # Tests for BaseGene.__hash__()
    def test_hash_consistent(self):
        """Test that hash is consistent for same gene."""
        gene = BaseGene(1, {10, 20})
        
        self.assertEqual(hash(gene), hash(gene))
    
    def test_hash_same_content_equal_hash(self):
        """Test that genes with same content have equal hashes."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(1, {10, 20})
        
        self.assertEqual(hash(gene1), hash(gene2))
    
    def test_hash_different_content_different_hash(self):
        """Test that genes with different content have different hashes."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(2, {10, 20})
        
        self.assertNotEqual(hash(gene1), hash(gene2))
    
    def test_hash_in_set(self):
        """Test that genes can be used in sets."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(1, {10, 20})
        gene3 = BaseGene(2, {10, 20})
        
        gene_set = {gene1, gene2, gene3}
        
        self.assertEqual(len(gene_set), 2)
    
    def test_hash_in_dict_key(self):
        """Test that genes can be used as dictionary keys."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(1, {10, 20})
        
        gene_dict = {gene1: 'value1', gene2: 'value2'}
        
        self.assertEqual(len(gene_dict), 1)
        self.assertEqual(gene_dict[gene2], 'value2')
    
    # Tests for BaseGene.clone()
    def test_clone_creates_copy(self):
        """Test that clone creates a new instance."""
        gene = BaseGene(1, {10, 20})
        cloned_gene = gene.clone()
        
        self.assertIsNot(cloned_gene, gene)
        self.assertEqual(cloned_gene, gene)
    
    def test_clone_independent_parts(self):
        """Test that cloned gene has independent partIDs set."""
        gene = BaseGene(1, {10, 20})
        cloned_gene = gene.clone()
        
        cloned_gene.partIDs.add(30)
        
        self.assertNotEqual(gene, cloned_gene)
        self.assertEqual(gene.partIDs, {10, 20})
        self.assertEqual(cloned_gene.partIDs, {10, 20, 30})
    
    def test_clone_preserves_context_id(self):
        """Test that clone preserves contextID."""
        gene = BaseGene(1, {10, 20})
        cloned_gene = gene.clone()
        
        self.assertEqual(cloned_gene.contextID, 1)
    
    def test_clone_empty_parts(self):
        """Test cloning gene with empty partIDs."""
        gene = BaseGene(1, set())
        cloned_gene = gene.clone()
        
        self.assertEqual(cloned_gene.partIDs, set())


if __name__ == '__main__':
    unittest.main()
