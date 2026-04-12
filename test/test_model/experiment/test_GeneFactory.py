#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 16:52:12 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from model.experiment.Gene import BaseGene
from model.experiment.GeneFactory import BaseGeneFactory


class TestBaseGeneFactory(unittest.TestCase):
    """
    The test cases for BaseGeneFactory.
    """
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Tests for createFromFile() - valid TSV files
    def test_create_from_file_valid_single_gene(self):
        """Test creating a single gene from TSV file."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\n')
            f.write('1\t[10, 20]\n')
        
        genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(genes), 1)
        self.assertEqual(genes[0].contextID, 1)
        self.assertEqual(genes[0].partIDs, {10, 20})
    
    def test_create_from_file_valid_multiple_genes(self):
        """Test creating multiple genes from TSV file."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\n')
            f.write('1\t[10, 20]\n')
            f.write('2\t[30]\n')
            f.write('3\t[40, 50, 60]\n')
        
        genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(genes), 3)
        self.assertEqual(genes[0].contextID, 1)
        self.assertEqual(genes[0].partIDs, {10, 20})
        self.assertEqual(genes[1].contextID, 2)
        self.assertEqual(genes[1].partIDs, {30})
        self.assertEqual(genes[2].contextID, 3)
        self.assertEqual(genes[2].partIDs, {40, 50, 60})
    
    def test_create_from_file_with_extra_columns(self):
        """Test TSV with extra columns are ignored."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\textra_col\n')
            f.write('1\t[10]\tignored_data\n')
        
        genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(genes), 1)
        self.assertEqual(genes[0].contextID, 1)
    
    def test_create_from_file_with_empty_parts(self):
        """Test creating gene with empty partIDs."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\n')
            f.write('1\t[]\n')
        
        genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(genes), 1)
        self.assertEqual(genes[0].partIDs, set())
    
    # Tests for createFromFile() - invalid files
    def test_create_from_file_missing_contextID_column(self):
        """Test that missing contextID column raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('partIDs\textra\n')
            f.write('[10]\tdata\n')
        
        with self.assertRaises(ValueError) as context:
            BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertIn('contextID', str(context.exception))
    
    def test_create_from_file_missing_partIDs_column(self):
        """Test that missing partIDs column raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\textra\n')
            f.write('1\tdata\n')
        
        with self.assertRaises(ValueError) as context:
            BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertIn('partIDs', str(context.exception))
    
    def test_create_from_file_missing_both_columns(self):
        """Test that missing both columns raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('col1\tcol2\n')
            f.write('data\tmore_data\n')
        
        with self.assertRaises(ValueError) as context:
            BaseGeneFactory.createFromFile(tsv_file)
        
        error_msg = str(context.exception)
        self.assertIn('contextID', error_msg)
        self.assertIn('partIDs', error_msg)
    
    def test_create_from_file_nonexistent(self):
        """Test that nonexistent file raises FileNotFoundError."""
        with self.assertRaises(FileNotFoundError):
            BaseGeneFactory.createFromFile(
                os.path.join(self.temp_dir, 'nonexistent.tsv'))
    
    def test_create_from_file_invalid_json_in_partIDs(self):
        """Test that invalid JSON in partIDs column raises error."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\n')
            f.write('1\tinvalid_json\n')
        
        with self.assertRaises(Exception):
            BaseGeneFactory.createFromFile(tsv_file)
    
    def test_create_from_file_invalid_contextID(self):
        """Test that invalid contextID raises error."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\n')
            f.write('not_a_number\t[10]\n')
        
        with self.assertRaises(Exception):
            BaseGeneFactory.createFromFile(tsv_file)
    
    def test_create_from_file_empty_data(self):
        """Test creating from file with only header."""
        tsv_file = os.path.join(self.temp_dir, 'genes.tsv')
        with open(tsv_file, 'w') as f:
            f.write('contextID\tpartIDs\n')
        
        genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(genes), 0)
    
    # Tests for dumpToDataFile()
    def test_dump_to_data_file_creates_valid_tsv(self):
        """Test that dump creates valid TSV file."""
        genes = [
            BaseGene(1, {10, 20}),
            BaseGene(2, {30}),
            BaseGene(3, {40, 50})
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        BaseGeneFactory.dumpToDataFile(genes, tsv_file)
        
        self.assertTrue(os.path.exists(tsv_file))
        
        with open(tsv_file, 'r') as f:
            lines = f.read().strip().split('\n')
            
        self.assertEqual(len(lines), 4)
        self.assertIn('contextID', lines[0])
        self.assertIn('partIDs', lines[0])
    
    def test_dump_to_data_file_writes_correct_data(self):
        """Test that dump writes correct data."""
        genes = [
            BaseGene(1, {10, 20}),
            BaseGene(2, {30})
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        BaseGeneFactory.dumpToDataFile(genes, tsv_file)
        
        with open(tsv_file, 'r') as f:
            lines = f.read().strip().split('\n')
            
        self.assertEqual(lines[1].split('\t')[0], '1')
        self.assertEqual(lines[2].split('\t')[0], '2')
    
    def test_dump_to_data_file_overwrites_existing(self):
        """Test that dump overwrites existing file."""
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        
        with open(tsv_file, 'w') as f:
            f.write('old_header\n1\t[32, 99]\n')
        
        genes = [BaseGene(1, {10, 20})]
        BaseGeneFactory.dumpToDataFile(genes, tsv_file)
        
        with open(tsv_file, 'r') as f:
            content = f.read()
        
        self.assertNotIn('old_header', content)
        self.assertIn('contextID', content)
    
    def test_dump_to_data_file_empty_list(self):
        """Test dumping empty list creates header only."""
        genes = []
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        BaseGeneFactory.dumpToDataFile(genes, tsv_file)
        
        with open(tsv_file, 'r') as f:
            content = f.read().strip()
        
        self.assertEqual(content, 'contextID\tpartIDs')
    
    # Tests for round-trip (dump then load)
    def test_dump_and_load_roundtrip(self):
        """Test round-trip of dump and load."""
        original_genes = [
            BaseGene(1, {10, 20}),
            BaseGene(2, {30}),
            BaseGene(3, {40, 50, 60})
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'roundtrip.tsv')
        BaseGeneFactory.dumpToDataFile(original_genes, tsv_file)
        loaded_genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(loaded_genes), len(original_genes))
        for i, gene in enumerate(original_genes):
            self.assertEqual(loaded_genes[i].contextID, gene.contextID)
            self.assertEqual(loaded_genes[i].partIDs, gene.partIDs)
    
    def test_dump_and_load_roundtrip_empty_parts(self):
        """Test round-trip with empty partIDs."""
        original_genes = [BaseGene(1, set())]
        
        tsv_file = os.path.join(self.temp_dir, 'empty_parts.tsv')
        BaseGeneFactory.dumpToDataFile(original_genes, tsv_file)
        loaded_genes = BaseGeneFactory.createFromFile(tsv_file)
        
        self.assertEqual(len(loaded_genes), 1)
        self.assertEqual(loaded_genes[0].partIDs, set())


if __name__ == '__main__':
    unittest.main()
