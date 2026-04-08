#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr 6 20:08:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
import os
import shutil
import tempfile
import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.context.ContextException import ContextTypeUnsupportedException
from model.context.ContextFactory import BaseContextFactory
from model.context.Replication import ReplicationalContext
from model.context.Transcription import TranscriptionalContext
from model.context.Translation import TranslationalContext
from model.context.Unit import ReplicationUnit, TranscriptionUnit
from model.context.UnitFactory import BaseUnitFactory


class TestBaseContextFactory(unittest.TestCase):
    """
    The test cases for BaseContextFactory.
    """
    def setUp(self) -> None:
        self.sampleFile1 = 'test_samples/Genbank/Sample2.gb'
        self.sampleFile2 = 'test_samples/Genbank/Sample3.gb'
        self.sampleFile3 = 'test_samples/Genbank/Sample4.gb'
        self.sampleFile4 = 'test_samples/Genbank/Sample5.gb'
        
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors = True)
    
    # Tests for availableType()
    def test_available_type_returns_list(self):
        """Test that availableType returns a list of strings."""
        result = BaseContextFactory.availableType()
        
        self.assertIsInstance(result, list)
        self.assertIn('replication', result)
        self.assertIn('transcription', result)
        self.assertIn('translation', result)
    
    def test_available_type_matches_unit_factory(self):
        """Test that availableType matches UnitFactory.availableUnit()."""
        context_types = BaseContextFactory.availableType()
        unit_types = BaseUnitFactory.availableUnit()
        
        self.assertEqual(set(context_types), set(unit_types))
    
    # Tests for createFromFile()
    def test_create_from_file_replication(self):
        """Test creating ReplicationalContext from files."""
        # Create minimal valid JSON files
        unit_data = {
            'name': 'test_origin',
            'unitType': 'replication',
            'references': '',
            'children': [
                {'name': 'ori', 'unitType': 'origin', 'references': '', 
                 'children': []}
            ]
        }
        
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        with open(unit_file, 'w') as f:
            json.dump(unit_data, f)
        
        ref_file = os.path.join(self.temp_dir, 'references.json')
        with open(ref_file, 'w') as f:
            f.write('[]')
        
        result = BaseContextFactory.createFromFile('replication', unit_file, 
                                                   ref_file)
        
        self.assertIsNotNone(result)
        self.assertIsInstance(result, ReplicationalContext)
        self.assertEqual(result.unit.name, 'test_origin')
    
    def test_create_from_file_transcription(self):
        """Test creating TranscriptionalContext from files."""
        unit_data = {
            'name': 'test_gene',
            'unitType': 'transcription',
            'references': '',
            'children': [
                {'name': 'prom', 'unitType': 'promoter', 'references': '', 
                 'children': []},
                {'name': 'term', 'unitType': 'terminator', 'references': '', 
                 'children': []}
            ]
        }
        
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        with open(unit_file, 'w') as f:
            json.dump(unit_data, f)
        
        ref_file = os.path.join(self.temp_dir, 'references.json')
        with open(ref_file, 'w') as f:
            f.write('[]')
        
        result = BaseContextFactory.createFromFile('transcription', unit_file, 
                                                   ref_file)
        
        self.assertIsNotNone(result)
        self.assertIsInstance(result, TranscriptionalContext)
    
    def test_create_from_file_translation(self):
        """Test creating TranslationalContext from files."""
        unit_data = {
            'name': 'test_cds',
            'unitType': 'translation',
            'references': '',
            'children': [
                {'name': 'rbs', 'unitType': 'rbs', 'references': '', 
                 'children': []}
            ]
        }
        
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        with open(unit_file, 'w') as f:
            json.dump(unit_data, f)
        
        ref_file = os.path.join(self.temp_dir, 'references.json')
        with open(ref_file, 'w') as f:
            f.write('[]')
        
        result = BaseContextFactory.createFromFile('translation', unit_file, 
                                                   ref_file)
        
        self.assertIsNotNone(result)
        self.assertIsInstance(result, TranslationalContext)
    
    def test_create_from_file_invalid_type(self):
        """Test that invalid context type raises exception."""
        
        with self.assertRaises(ContextTypeUnsupportedException):
            BaseContextFactory.createFromFile('invalid_type', '/path.json', 
                                              '/ref.json')
    
    def test_create_from_file_missing_unit_file(self):
        """Test that missing unit file raises FileNotFoundError."""
        ref_file = os.path.join(self.temp_dir, 'references.json')
        with open(ref_file, 'w') as f:
            f.write('[]')
        
        with self.assertRaises(FileNotFoundError):
            BaseContextFactory.createFromFile('replication', 
                                              '/nonexistent/unit.json', 
                                              ref_file)
    
    def test_create_from_file_invalid_unit_json(self):
        """Test that invalid unit JSON raises error."""
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        with open(unit_file, 'w') as f:
            f.write('invalid json {{}')
        
        ref_file = os.path.join(self.temp_dir, 'references.json')
        with open(ref_file, 'w') as f:
            f.write('[]')
        
        # Should raise JSONDecodeError or similar
        with self.assertRaises(Exception):
            BaseContextFactory.createFromFile('replication',unit_file,ref_file)
    
    def test_create_from_file_missing_refs_file(self):
        """Test that missing references file raises error."""
        # Create minimal valid unit file
        unit = ReplicationUnit('test_unit')
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        BaseUnitFactory.dumpToDataFile(unit, unit_file)
        
        with self.assertRaises(FileNotFoundError):
            BaseContextFactory.createFromFile('replication', unit_file, 
                                              '/nonexistent/refs.json')
    
    # Tests for dumpToDataFile()
    def test_dump_to_data_files_creates_valid_json(self):
        """Test that dump creates valid JSON files."""
        
        unit = TranscriptionUnit('test_prom')
        ref_list = ReferenceList([])
        
        context = TranscriptionalContext(0, 'E. coli', unit, 'Test_Context', 
                                         ref_list)
        
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        ref_file = os.path.join(self.temp_dir, 'references.json')
        
        BaseContextFactory.dumpToDataFile(context, unit_file, ref_file)
        
        # Verify files exist
        self.assertTrue(os.path.exists(unit_file))
        self.assertTrue(os.path.exists(ref_file))
        
        # Verify JSON is valid
        with open(unit_file, 'r') as f:
            json.load(f)
        
        with open(ref_file, 'r') as f:
            ref_data = json.load(f)
            self.assertIsInstance(ref_data, list)
    
    def test_dump_and_load_roundtrip(self):
        """Test round-trip of dump and load for replication context."""
        unit = ReplicationUnit('roundtrip_test')
        ref_list = ReferenceList([])
        
        original_context = ReplicationalContext(0, 'E. coli', unit, 'RT_Test', 
                                                ref_list)
        
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        ref_file = os.path.join(self.temp_dir, 'references.json')
        
        # Dump
        BaseContextFactory.dumpToDataFile(original_context,unit_file,ref_file)
        
        # Load
        loaded_context = BaseContextFactory.createFromFile('replication', 
                                                           unit_file, ref_file)
        
        self.assertIsNotNone(loaded_context)
        self.assertEqual(loaded_context.unit.name, original_context.unit.name)
    
    def test_dump_overwrites_existing_files(self):
        """Test that dump overwrites existing files."""
        # Create initial content
        unit_file = os.path.join(self.temp_dir, 'unit.json')
        with open(unit_file, 'w') as f:
            f.write('{"old": "data"}')
        
        ref_file = os.path.join(self.temp_dir, 'references.json')
        with open(ref_file, 'w') as f:
            f.write('[]')
        
        # Create context and dump (should overwrite)
        unit = ReplicationUnit('new_unit')
        context = ReplicationalContext(0, 'E. coli', unit, 'New_Test')
        
        BaseContextFactory.dumpToDataFile(context, unit_file, ref_file)
        
        # Verify overwritten
        with open(unit_file, 'r') as f:
            data = json.load(f)
            self.assertEqual(data['name'], 'new_unit')
    
    # Tests for createFromSequenceFile() and createFromSequenceFiles()
    def test_create_from_sequence_file_genbank(self):
        """Test creating context from GenBank file."""
        context_rep = BaseContextFactory.createFromSequenceFile(
            self.sampleFile1, 'genbank', 'replication', 
            'Test Organism', 'test_context')
        
        self.assertIsNotNone(context_rep)
    
    def test_create_from_sequence_file_genbank_with_features(self):
        """Test creating transcription context with specific features."""
        context_trans = BaseContextFactory.createFromSequenceFile(
            self.sampleFile2, 'genbank', 'transcription',
            'Escherichia coli', 'lac_promoter',
            startFeature = 'lacZ', stopFeature = '', qualifierKey = 'label')
        
        self.assertIsNotNone(context_trans)
    
    def test_create_from_sequence_files_single(self):
        """Test that single file delegates to createFromSequenceFile."""
        context = BaseContextFactory.createFromSequenceFiles(
            [self.sampleFile2], 'genbank', 'transcription',
            'Test Organism', 'single_test')
        
        self.assertIsNotNone(context)
    def test_create_from_sequence_files_multiple(self):
        """Test creating context from multiple sequence files."""
        context_multi = BaseContextFactory.createFromSequenceFiles(
            [self.sampleFile3, self.sampleFile4], 
            'genbank', 'translation', 'Test Organism', 'multi_file_context')
        
        self.assertIsNotNone(context_multi)


if __name__ == '__main__':
    unittest.main()
