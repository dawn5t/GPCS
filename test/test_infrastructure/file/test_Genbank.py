#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 18:34:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.file.Genbank import GenbankFile
from infrastructure.file.Sequence import LocationRange


class TestGenBankFile(unittest.TestCase):
    """
    The test cases for GenbankFile.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/Genbank/Sample.gb'
    
    # Tests for GenbankFile.extractLocationRanges()
    def test_extractLocationRanges_simple(self):
        """Test simple range extraction (e.g., '1..10')."""
        result = GenbankFile.extractLocationRanges('1..10')
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], LocationRange)
        self.assertEqual(result[0].start, 1)
        self.assertEqual(result[0].stop, 10)
        self.assertFalse(result[0].complement)
    
    def test_extractLocationRanges_single_position(self):
        """Test single position extraction (e.g., '5')."""
        result = GenbankFile.extractLocationRanges('5')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].start, 5)
        self.assertEqual(result[0].stop, 5)
        self.assertFalse(result[0].complement)
    
    def test_extractLocationRanges_complement(self):
        """Test complement range extraction (e.g., 'complement(1..10)')."""
        result = GenbankFile.extractLocationRanges('complement(1..10)')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].start, 1)
        self.assertEqual(result[0].stop, 10)
        self.assertTrue(result[0].complement)
    
    def test_extractLocationRanges_join(self):
        """Test joined range extraction (e.g., 'join(1..5,10..15)')."""
        result = GenbankFile.extractLocationRanges('join(1..5,10..15)')
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].start, 1)
        self.assertEqual(result[0].stop, 5)
        self.assertEqual(result[1].start, 10)
        self.assertEqual(result[1].stop, 15)
        self.assertFalse(result[0].complement)
        self.assertFalse(result[1].complement)
    
    def test_extractLocationRanges_join_with_complement(self):
        """Test joined range with complement."""
        result = \
            GenbankFile.extractLocationRanges('complement(join(1..5,10..15))')
        self.assertEqual(len(result), 2)
        self.assertTrue(result[0].complement)
        self.assertTrue(result[1].complement)
    
    def test_extractLocationRanges_empty(self):
        """Test empty location string."""
        result = GenbankFile.extractLocationRanges('')
        self.assertEqual(len(result), 0)
    
    # Tests for GenbankFile.extractSequenceByLocations()
    def test_extractSequenceByLocations_simple(self):
        """Test simple sequence extraction."""
        sequence = 'TTTCGTTCCA CTGAGCGTCA'.replace(' ', '')
        location = LocationRange(1, 4)
        result = GenbankFile.extractSequenceByLocations(sequence, [location])
        self.assertEqual(result, 'TTTC')
    
    def test_extractSequenceByLocations_middle(self):
        """Test sequence extraction from middle of sequence."""
        sequence = 'GCGTATATGC'.replace(' ', '')
        # 1-based position 2 to 6 gives characters at indices 1-5 
        # (Python slice) which is 5 characters: CGTAT
        location = LocationRange(2, 6)
        result = GenbankFile.extractSequenceByLocations(sequence, [location])
        self.assertEqual(result, 'CGTAT')
    
    def test_extractSequenceByLocations_single_position(self):
        """Test single position sequence extraction."""
        sequence = 'GCGTATATGC'
        location = LocationRange(3, 3)
        result = GenbankFile.extractSequenceByLocations(sequence, [location])
        self.assertEqual(result, 'G')
    
    def test_extractSequenceByLocations_complement(self):
        """Test complement sequence extraction."""
        sequence = 'ATGC'
        location = LocationRange(1, 4, complement=True)
        result = GenbankFile.extractSequenceByLocations(sequence, [location])
        # Reverse: GCAT, Complement: CGTA
        self.assertEqual(result, 'GCAT')
    
    def test_extractSequenceByLocations_join(self):
        """Test joined sequence extraction."""
        sequence = 'GCGTATATGC'
        locations = [LocationRange(1, 2), LocationRange(9, 10)]
        result = GenbankFile.extractSequenceByLocations(sequence, locations)
        self.assertEqual(result, 'GCGC')
    
    # Tests for GenbankFile.getFeatureGroupByQualifier()
    def test_getFeatureGroupByQualifier_with_start_stop(self):
        """Test extracting features between start and stop qualifiers."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getFeatureGroupByQualifier(
            startValue='test promoter',
            stopValue='test terminator',
            name='label'
        )
        
        self.assertGreater(len(records), 0)
        # Should have locus from the sample file
        self.assertEqual(records[0].locus, 'Sample')
    
    def test_getFeatureGroupByQualifier_empty_start_stop(self):
        """Test extracting all features when start and stop are empty."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getFeatureGroupByQualifier(startValue = '',
                                                     stopValue = '',
                                                     name = 'label')
        
        self.assertGreater(len(records), 0)
        # Should include all features from first to last
        self.assertEqual(records[0].locus, 'Sample')
    
    def test_getFeatureGroupByQualifier_nonexistent(self):
        """Test with non-existent qualifier values."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getFeatureGroupByQualifier(startValue = 
                                                     'nonexistent',
                                                     stopValue = 
                                                     'also_nonexistent',
                                                     name = 'label')
        
        # Should return empty list when no matches found
        self.assertEqual(len(records), 0)
    
    # Tests for GenbankFile.getSequencesByQualifier()
    def test_getSequencesByQualifier_promoter(self):
        """Test extracting sequences by promoter label."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getSequencesByQualifier(value = 'test promoter',
                                                  name = 'label')
        
        self.assertGreater(len(records), 0)
        self.assertEqual(records[0].locus, 'Sample')
        self.assertGreater(len(records[0].features), 0)
        self.assertEqual(records[0].features[0].key, 'promoter')
        self.assertEqual(records[0].features[0].sequence, 'TTTCGTTCCA')
    
    def test_getSequencesByQualifier_terminator(self):
        """Test extracting sequences by terminator label."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getSequencesByQualifier(value = 'test terminator',
                                                  name = 'label')
        
        self.assertGreater(len(records), 0)
        self.assertEqual(records[0].locus, 'Sample')
        self.assertGreater(len(records[0].features), 0)
        self.assertEqual(records[0].features[0].key, 'terminator')
    
    def test_getSequencesByQualifier_source(self):
        """Test extracting sequences by source mol_type."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getSequencesByQualifier(value = 'other DNA', 
                                                  name = 'mol_type')
        
        self.assertGreater(len(records), 0)
        self.assertEqual(records[0].locus, 'Sample')
    
    def test_getSequencesByQualifier_nonexistent(self):
        """Test querying for non-existent qualifier value."""
        gb_file = GenbankFile(self.sampleFile)
        records = gb_file.getSequencesByQualifier(value = 'does_not_exist',
                                                  name = 'label')
        
        self.assertEqual(len(records), 0)
    
    # Tests for GenbankFile.getFeaturesByLocation()
    def test_getFeaturesByLocation_promoter(self):
        """Test extracting features within a location range."""
        gb_file = GenbankFile(self.sampleFile)
        # Promoter is at 1..10
        location = LocationRange(1, 10)
        features = gb_file.getFeaturesByLocation('Sample', location)
        
        self.assertGreater(len(features), 0)
        self.assertEqual(features[0].key, 'promoter')
    
    def test_getFeaturesByLocation_source(self):
        """Test extracting source feature that covers query range."""
        gb_file = GenbankFile(self.sampleFile)
        # Source is at 1..20 (includes the query range, not vice versa)
        location = LocationRange(5, 8)
        features = gb_file.getFeaturesByLocation('Sample', location)
        
        self.assertEqual(len(features), 0)
    
    def test_getFeaturesByLocation_terminator(self):
        """Test extracting terminator feature."""
        gb_file = GenbankFile(self.sampleFile)
        # Terminator is at 15..20
        location = LocationRange(15, 20)
        features = gb_file.getFeaturesByLocation('Sample', location)
        
        self.assertGreater(len(features), 0)
        self.assertEqual(features[0].key, 'terminator')
    
    def test_getFeaturesByLocation_no_features(self):
        """Test extracting features outside sequence range."""
        gb_file = GenbankFile(self.sampleFile)
        # Sequence is only 20 bp
        location = LocationRange(100, 110)
        features = gb_file.getFeaturesByLocation('Sample', location)
        
        self.assertEqual(len(features), 0)
    
    def test_getFeaturesByLocation_wrong_locus(self):
        """Test with wrong locus name."""
        gb_file = GenbankFile(self.sampleFile)
        location = LocationRange(1, 10)
        features = gb_file.getFeaturesByLocation('WrongLocus', location)
        
        self.assertEqual(len(features), 0)

if __name__ == '__main__':
    unittest.main()
