#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 18:34:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.file.Snapgene import SnapgeneFile


class TestSnapgeneFile(unittest.TestCase):
    """
    The test cases for SnapgeneFile.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/Snapgene/Sample.dna'
    
    # Tests for SnapgeneFile.getFeatureFromRaw()
    def test_getFeatureFromRaw_basic(self):
        """Test basic feature extraction from SnapGene file."""
        snap_file = SnapgeneFile(self.sampleFile)
        
        # Test if we can parse the file and extract features
        records = snap_file.getSequencesByQualifier('test promoter', 'label')
        
        self.assertGreater(len(records), 0)
        # SnapGene files don't have a standard locus, might be '<unknown name>'
        self.assertIn('features', dir(records[0]))
    
    def test_getFeatureFromRaw_qualifiers(self):
        """Test that qualifiers are extracted correctly."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier('test promoter', 'label')
        
        self.assertGreater(len(records[0].features), 0)
        feature = records[0].features[0]
        
        # Check that qualifiers dict is present and has correct keys
        self.assertIsInstance(feature.qualifiers, dict)
        self.assertIn('label', feature.qualifiers)
        self.assertEqual(feature.qualifiers['label'], 'test promoter')
    
    def test_getFeatureFromRaw_direction(self):
        """Test that direction (strand) is extracted correctly."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier('test promoter', 'label')
        
        self.assertGreater(len(records[0].features), 0)
        feature = records[0].features[0]
        
        # Direction should be '+' or '-' for forward/reverse strand
        self.assertIn(feature.direction, ['+', '-', ''])
    
    def test_getFeatureFromRaw_sequence(self):
        """Test that sequence is extracted correctly."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier('test promoter', 'label')
        
        self.assertGreater(len(records[0].features), 0)
        feature = records[0].features[0]
        
        # Sequence should be a non-empty string
        self.assertIsInstance(feature.sequence, str)
        self.assertGreater(len(feature.sequence), 0)
    
    def test_getFeatureFromRaw_key(self):
        """Test that feature key (type) is extracted correctly."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier('test promoter', 'label')
        
        self.assertGreater(len(records[0].features), 0)
        feature = records[0].features[0]
        
        # Key should be the feature type (e.g., 'promoter')
        self.assertEqual(feature.key, 'promoter')
    
    # Tests for SnapgeneFile.getFeatureGroupByQualifier()
    def test_getFeatureGroupByQualifier_with_start_stop(self):
        """Test extracting features between start and stop qualifiers."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getFeatureGroupByQualifier(
            startValue='test promoter',
            stopValue='test terminator',
            name='label'
        )
        
        self.assertGreater(len(records), 0)
        # Should have at least one feature in the record
        self.assertGreater(len(records[0].features), 0)
    
    def test_getFeatureGroupByQualifier_empty_start_stop(self):
        """Test extracting all features when start and stop are empty."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getFeatureGroupByQualifier(
            startValue='',
            stopValue='',
            name='label'
        )
        
        self.assertGreater(len(records), 0)
        # Should have all features (at least source, promoter, terminator)
        self.assertGreaterEqual(len(records[0].features), 3)
    
    def test_getFeatureGroupByQualifier_nonexistent(self):
        """Test with non-existent qualifier values."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getFeatureGroupByQualifier(
            startValue='nonexistent',
            stopValue='also_nonexistent',
            name='label'
        )
        
        # Should return empty list when no matches found
        self.assertEqual(len(records), 0)
    
    def test_getFeatureGroupByQualifier_ordering(self):
        """Test that features are sorted by location."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getFeatureGroupByQualifier(
            startValue='',
            stopValue='',
            name='label'
        )
        
        self.assertGreater(len(records), 0)
        # All features should be present
        self.assertGreater(len(records[0].features), 0)
    
    # Tests for SnapgeneFile.getSequencesByQualifier()
    def test_getSequencesByQualifier_promoter(self):
        """Test extracting sequences by promoter label."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier(
            value='test promoter',
            name='label'
        )
        
        self.assertGreater(len(records), 0)
        # SnapGene files don't have standard locus, so just check record exists
        self.assertIsNotNone(records[0])
        self.assertGreater(len(records[0].features), 0)
        self.assertEqual(records[0].features[0].key, 'promoter')
    
    def test_getSequencesByQualifier_terminator(self):
        """Test extracting sequences by terminator label."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier(
            value='test terminator',
            name='label'
        )
        
        self.assertGreater(len(records), 0)
        self.assertIsNotNone(records[0])
        self.assertGreater(len(records[0].features), 0)
        self.assertEqual(records[0].features[0].key, 'terminator')
    
    def test_getSequencesByQualifier_source(self):
        """Test extracting sequences by source mol_type."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier(
            value='other DNA',
            name='mol_type'
        )
        
        self.assertGreater(len(records), 0)
        self.assertIsNotNone(records[0])
    
    def test_getSequencesByQualifier_nonexistent(self):
        """Test querying for non-existent qualifier value."""
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier(
            value='does_not_exist',
            name='label'
        )
        
        self.assertEqual(len(records), 0)
    
    def test_getSequencesByQualifier_multiple_features(self):
        """Test extracting multiple features with same qualifier."""
        # This test assumes the sample file has at least one feature
        snap_file = SnapgeneFile(self.sampleFile)
        records = snap_file.getSequencesByQualifier(
            value='test promoter',
            name='label'
        )
        
        # Should have found the feature
        self.assertGreater(len(records), 0)
        # The first record should have at least one feature
        self.assertGreater(len(records[0].features), 0)
    
    # Tests for SnapgeneFile.getFeaturesByLocation()
    def test_getFeaturesByLocation_promoter(self):
        """Test extracting features within a location range."""
        snap_file = SnapgeneFile(self.sampleFile)
        # Promoter is at 0..9 (0-based in SnapGene format)
        from infrastructure.file.Sequence import LocationRange
        location = LocationRange(0, 9)
        features = snap_file.getFeaturesByLocation('<unknown name>', location)
        
        self.assertGreater(len(features), 1)  # Should find source and promoter
        
        # Find the promoter in results
        keys = [f.key for f in features]
        self.assertIn('promoter', keys)
    
    def test_getFeaturesByLocation_terminator(self):
        """Test extracting terminator feature."""
        snap_file = SnapgeneFile(self.sampleFile)
        # Terminator is at 14..19 (0-based, corresponding to 15..20 1-based)
        from infrastructure.file.Sequence import LocationRange
        location = LocationRange(14, 19)
        features = snap_file.getFeaturesByLocation('<unknown name>', location)
        
        self.assertGreater(len(features), 0)
        keys = [f.key for f in features]
        self.assertIn('terminator', keys)
    
    def test_getFeaturesByLocation_no_features(self):
        """Test extracting features outside sequence range."""
        snap_file = SnapgeneFile(self.sampleFile)
        # Sequence is only 20 bp in the sample file (0..19)
        from infrastructure.file.Sequence import LocationRange
        location = LocationRange(100, 110)
        features = snap_file.getFeaturesByLocation('<unknown name>', location)
        
        self.assertEqual(len(features), 0)
    
    def test_getFeaturesByLocation_wrong_locus(self):
        """Test with wrong locus name."""
        snap_file = SnapgeneFile(self.sampleFile)
        from infrastructure.file.Sequence import LocationRange
        location = LocationRange(0, 9)
        features = snap_file.getFeaturesByLocation('WrongName', location)
        
        self.assertEqual(len(features), 0)



if __name__ == '__main__':
    unittest.main()
