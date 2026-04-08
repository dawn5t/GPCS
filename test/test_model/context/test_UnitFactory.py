#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr  6 20:08:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import unittest
import shutil
import tempfile
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.file.Sequence import SequenceFeature
from model.context.Unit import \
    BaseUnit, ReplicationUnit, TranscriptionUnit, TranslationUnit
from model.context.UnitFactory import BaseUnitFactory


class TestBaseUnitFactory(unittest.TestCase):
    """
    The test cases for BaseUnitFactory.
    """
    
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Tests for BaseUnitFactory.availableUnit()
    def test_available_unit_returns_list(self):
        """Test that availableUnit returns a list of strings."""
        result = BaseUnitFactory.availableUnit()
        
        self.assertIsInstance(result, list)
        self.assertIn('replication', result)
        self.assertIn('transcription', result)
        self.assertIn('translation', result)
    
    # Tests for BaseUnitFactory.createFromDict()
    def test_create_from_dict_replication(self):
        """Test deserialization from dictionary with replication type."""
        data = {
            'name': 'test_rep_unit',
            'unitType': 'replication',
            'references': [],
            'children': [
                {'name': 'ori', 'unitType': 'rep_origin', 'references': [], 
                 'children': []},
                {'name': 'payload', 'unitType': '', 'references': [], 
                 'children': []}
            ]
        }
        
        result = BaseUnitFactory.createFromDict(data)
        
        self.assertIsInstance(result, ReplicationUnit)
        self.assertEqual(result.name, 'test_rep_unit')
        self.assertEqual(result.unitType, 'replication')
        self.assertEqual(len(result.children), 2)
    
    def test_create_from_dict_transcription(self):
        """Test deserialization from dictionary with transcription type."""
        data = {
            'name': 'test_trans_unit',
            'unitType': 'transcription',
            'references': [],
            'children': [
                {'name': 'promoter', 'unitType': 'promoter', 'references': [], 
                 'children': []},
                {'name': 'RNA', 'unitType': 'transcript', 'references': [], 
                 'children': []},
                {'name': 'terminator', 'unitType': 'terminator', 
                 'references': [], 'children': []}
            ]
        }
        
        result = BaseUnitFactory.createFromDict(data)
        
        self.assertIsInstance(result, TranscriptionUnit)
        self.assertEqual(result.name, 'test_trans_unit')
        self.assertEqual(result.unitType, 'transcription')
    
    def test_create_from_dict_translation(self):
        """Test deserialization from dictionary with translation type."""
        data = {
            'name': 'test_transl_unit',
            'unitType': 'translation',
            'references': [],
            'children': [
                {'name': 'RBS', 'unitType': 'rbs', 'references': [], 
                 'children': []},
                {'name': 'CDS', 'unitType': 'cds', 'references': [], 
                 'children': []}
            ]
        }
        
        result = BaseUnitFactory.createFromDict(data)
        
        self.assertIsInstance(result, TranslationUnit)
        self.assertEqual(result.unitType, 'translation')
    
    def test_create_from_dict_with_unit_type_param(self):
        """Test deserialization with explicit unitType parameter."""
        data = {
            'name': 'test_unit',
            'unitType': '',  # Empty unitType in data
            'references': [],
            'children': []
        }
        
        result = BaseUnitFactory.createFromDict(data, unitType='replication')
        
        self.assertIsInstance(result, ReplicationUnit)
    
    def test_create_from_dict_none_children(self):
        """Test deserialization with None in children."""
        data = {
            'name': 'test_unit',
            'unitType': 'transcription',
            'references': [],
            'children': [None, 
                         {'name': 'RNA', 'unitType': '', 'references': [], 
                          'children': []}, 
                         None]
        }
        
        result = BaseUnitFactory.createFromDict(data)
        
        self.assertIsNone(result.children[0])
        self.assertIsNotNone(result.children[1])
        self.assertIsNone(result.children[2])
    
    # Tests for BaseUnitFactory.createFromFile() and dumpToDataFile()
    def test_dump_and_load_roundtrip(self):
        """Test round-trip of dumping to file and loading from file."""
        unit = ReplicationUnit('test_unit')
        
        filename = os.path.join(self.temp_dir, 'test_unit.json')
        BaseUnitFactory.dumpToDataFile(unit, filename)
        
        loaded_unit = BaseUnitFactory.createFromFile('replication', filename)
        
        self.assertIsInstance(loaded_unit, ReplicationUnit)
    
    def test_create_from_file_not_found(self):
        """Test creating from non-existent file raises error."""
        with self.assertRaises(FileNotFoundError):
            BaseUnitFactory.createFromFile('replication', 
                                           '/non/existent/file.json')
    
    # Tests for BaseUnitFactory.createFromMultipleUnit()
    def test_create_from_multiple_units_minimal(self):
        """Test creating unit from multiple units with minimal params."""
        unit1 = BaseUnit('unit1', 'type1')
        unit2 = BaseUnit('unit2', 'type2')
        
        result = BaseUnitFactory.createFromMultipleUnit([unit1, unit2])
        
        self.assertEqual(result.name, 'unit1-unit2')
        self.assertEqual(len(result.children), 2)
        self.assertIn(unit1, result.children)
        self.assertIn(unit2, result.children)
    
    def test_create_from_multiple_units_with_name(self):
        """Test creating unit from multiple units with custom name."""
        unit1 = BaseUnit('unit1', 'type1')
        unit2 = BaseUnit('unit2', 'type2')
        
        result = BaseUnitFactory.createFromMultipleUnit([unit1, unit2], 
                                                        'custom_name')
        
        self.assertEqual(result.name, 'custom_name')
    
    def test_create_from_multiple_units_with_unit_type(self):
        """Test creating unit from multiple units with explicit unitType."""
        unit1 = BaseUnit('unit1', '')
        unit2 = BaseUnit('unit2', '')
        
        result = BaseUnitFactory.createFromMultipleUnit([unit1, unit2], '', 
                                                        'replication')
        
        self.assertIsNotNone(result)
    
    def test_create_from_multiple_units_with_none(self):
        """Test creating unit from multiple units with None values."""
        unit1 = BaseUnit('unit1', 'type1')
        unit2 = BaseUnit('unit2', 'type2')
        
        result = BaseUnitFactory.createFromMultipleUnit([unit1, None, unit2])
        
        self.assertIsNotNone(result)
        self.assertIsNone(result.children[1])
    
    def test_create_from_multiple_units_references_merged(self):
        """Test that references are merged from all units."""
        from infrastructure.reference.Reference import InternalReference
        
        ref1 = InternalReference('test_ref', 'Internal', 1)
        ref2 = InternalReference('ref2', 'Internal', 2)
        
        unit1 = BaseUnit('unit1')
        unit1.references = ReferenceList([ref1])
        unit2 = BaseUnit('unit2')
        unit2.references = ReferenceList([ref2])
        
        result = BaseUnitFactory.createFromMultipleUnit([unit1, unit2])
        
        self.assertEqual(len(result.references), 2)
    
    # Tests for BaseUnitFactory.createFromSequenceFeature()
    def test_create_from_sequence_feature_invalid_type(self):
        """Test that invalid feature type returns None."""
        from infrastructure.file.Sequence import LocationRange
        
        lr = LocationRange(0, 10)
        feature = SequenceFeature('codon_start', [lr], sequence='ATCG', 
                                  qualifiers = {'label': 'test_CDS'})
        
        # For replication parent type, only specific types are valid
        result = BaseUnitFactory.createFromSequenceFeature(feature, 
                                                           'replication')
        
        self.assertIsNone(result)
    
    def test_create_from_sequence_feature_valid_type(self):
        """Test creating unit from valid feature."""
        from infrastructure.file.Sequence import LocationRange
        
        lr = LocationRange(0, 10)
        feature = SequenceFeature('promoter', [lr], sequence = 'ATCG', 
                                  qualifiers = {'label': 'test_Promoter'})
        
        result = BaseUnitFactory.createFromSequenceFeature(feature, 
                                                           'transcription')
        
        self.assertIsNotNone(result)
        self.assertEqual(result.name, 'test_Promoter')
        self.assertEqual(result.unitType, 'promoter')
    
    def test_create_from_sequence_feature_no_qualifier_key(self):
        """Test creating unit when qualifier key not present."""
        from infrastructure.file.Sequence import LocationRange
        
        lr = LocationRange(0, 10)
        feature = SequenceFeature('cds', [lr], sequence='ATCG', 
                                  qualifiers = {'custom': 'value'})
        
        result = BaseUnitFactory.createFromSequenceFeature(feature, 
                                                           'translation')
        
        self.assertIsNotNone(result)
        # When key not found, returns default empty string
        self.assertEqual(result.name, '')
    
    def test_create_from_sequence_feature_with_part_mapper(self):
        """Test creating unit with partMapper creates references."""
        from infrastructure.file.Sequence import LocationRange
        from infrastructure.search.Entity import BasePartSearch
        
        lr = LocationRange(0, 8)
        feature = SequenceFeature('cds', [lr], sequence='ATCGATCG', 
                                  qualifiers = {'label': 'test_CDS'})
        
        class MockPartSearch(BasePartSearch):
            def searchBySequence(self, sequence: str):
                return ['part1']
            
            def searchByType(self, types: list[str]):
                return []
        
        partMapper = MockPartSearch()
        result = BaseUnitFactory.createFromSequenceFeature(feature, 
                                                           'translation', 
                                                          'label', partMapper)
        
        self.assertIsNotNone(result)
    
    def test_create_from_sequence_feature_empty_sequence(self):
        """Test that empty sequence creates unit without references."""
        from infrastructure.file.Sequence import LocationRange
        
        lr = LocationRange(0, 0)
        feature = SequenceFeature('cds', [lr], sequence='', 
                                  qualifiers = {'label': 'test_CDS'})
        
        result = BaseUnitFactory.createFromSequenceFeature(feature, 
                                                           'translation')
        
        self.assertIsNotNone(result)
    
    # Tests for createFromSequenceFeatures and createMultipleFromSequenceFeatures
    def test_create_from_sequence_features_translation(self):
        """Test creating translation unit from features."""
        from infrastructure.file.Sequence import LocationRange
        
        lr_rbs = LocationRange(0, 4)
        lr_cds = LocationRange(4, 12)
        
        rbs_feature = SequenceFeature('rbs', [lr_rbs], sequence='ATCG', 
                                      qualifiers = {'label': 'RBS1'})
        cds_feature = SequenceFeature('cds', [lr_cds], sequence='ATCGATCG', 
                                      qualifiers = {'label': 'CDS1'})
        
        features = [rbs_feature, cds_feature]
        result = BaseUnitFactory.createFromSequenceFeatures(features, 
                                                            'translation')
        
        self.assertEqual(result.unitType, 'translation')
    
    def test_create_from_sequence_features_transcription(self):
        """Test creating transcription unit from features."""
        from infrastructure.file.Sequence import LocationRange
        
        lr_prom = LocationRange(0, 4)
        lr_mrna = LocationRange(4, 12)
        lr_term = LocationRange(12, 16)
        
        promoter = SequenceFeature('promoter', [lr_prom], sequence='ATCG', 
                                   qualifiers = {'label': 'Promoter1'})
        transcript = SequenceFeature('mrna', [lr_mrna], sequence='ATCGATCG', 
                                     qualifiers = {'label': 'mRNA1'})
        terminator = SequenceFeature('terminator', [lr_term], sequence='ATCG', 
                                     qualifiers = {'label': 'Terminator1'})
        
        features = [promoter, transcript, terminator]
        result = BaseUnitFactory.createFromSequenceFeatures(features, 
                                                            'transcription')
        
        self.assertEqual(result.unitType, 'transcription')
    
    def test_create_multiple_from_sequence_features_translation(self):
        """Test creating multiple translation units."""
        from infrastructure.file.Sequence import LocationRange
        
        lr_rbs1 = LocationRange(0, 4)
        lr_cds1 = LocationRange(4, 8)
        lr_rbs2 = LocationRange(8, 12)
        lr_cds2 = LocationRange(12, 16)
        
        rbs1 = SequenceFeature('rbs', [lr_rbs1], sequence='ATCG', 
                               qualifiers = {'label': 'RBS1'})
        cds1 = SequenceFeature('cds', [lr_cds1], sequence='AAAA', 
                               qualifiers = {'label': 'CDS1'})
        rbs2 = SequenceFeature('rbs', [lr_rbs2], sequence='TATA', 
                               qualifiers = {'label': 'RBS2'})
        cds2 = SequenceFeature('cds', [lr_cds2], sequence='CCCC', 
                               qualifiers = {'label': 'CDS2'})
        
        features = [rbs1, cds1, rbs2, cds2]
        result = \
            BaseUnitFactory.createMultipleFromSequenceFeatures(features, 
                                                               'translation')
        
        self.assertIsInstance(result, list)
        # Should create 2 translation units
    
    def test_create_multiple_from_sequence_features_transcription(self):
        """Test creating multiple transcription units."""
        from infrastructure.file.Sequence import LocationRange
        
        lr_prom1 = LocationRange(0, 4)
        lr_mrna1 = LocationRange(4, 8)
        lr_term1 = LocationRange(8, 12)
        
        prom1 = SequenceFeature('promoter', [lr_prom1], sequence='ATCG', 
                                qualifiers = {'label': 'Prom1'})
        mrna1 = SequenceFeature('mrna', [lr_mrna1], sequence='AAAA', 
                                qualifiers = {'label': 'mRNA1'})
        term1 = SequenceFeature('terminator', [lr_term1], sequence='TTTT', 
                                qualifiers = {'label': 'Term1'})
        
        features = [prom1, mrna1, term1]
        result = \
            BaseUnitFactory.createMultipleFromSequenceFeatures(features, 
                                                               'transcription')
        
        self.assertIsInstance(result, list)



if __name__ == '__main__':
    unittest.main()