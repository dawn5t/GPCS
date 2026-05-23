#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov 15 12:24:40 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import Bio.SeqFeature
import Bio.SeqIO.SnapGeneIO
import Bio.SeqRecord
from .Sequence import \
    LocationRange, QualifierValue, SequenceFeature, SequenceRecord, \
    SequenceFile


class SnapgeneFile(SequenceFile):
    """
    The class for parsing SnapGene files.
    """
    @staticmethod
    def getFeatureFromRaw(feature: Bio.SeqFeature, 
                          sequence: str) -> SequenceFeature:
        """
        Convert a raw feature parsed by BioPython into a SequenceFeature 
        object.

        Parameters
        ----------
        feature : Bio.SeqFeature
            A Bio.SeqFeature object representing a feature associated with a 
            record in a sequence file.
        sequence: str
            A string representing the sequence associated with the parent 
            record of the feature.

        Returns
        -------
        SequenceFeature
            The corresponding SequenceFeature object.
        """
        if feature.strand > 0:
            direction = '+' 
        elif feature.strand < 0:
            direction = '-' 
        else:
            direction = ''
        
        locationRanges = [LocationRange(int(X.start), int(X.end), X.strand < 0) 
                          for X in feature.location.parts]
        sequence = feature.location.extract(sequence)
        
        # Remove the paired quotes in values if any
        qualifiers = {key: 
                      QualifierValue(values = [X[1 : -1] 
                                               if type(X) == str and 
                                                  X[0] == X[-1] == '"' 
                                               else str(X) 
                                               for X in values
                                               if X != 'Unknown']) 
                      for key, values in feature.qualifiers.items()
                      if len(values) > 0}
        
        return SequenceFeature(feature.type, locationRanges, direction, 
                               str(sequence), qualifiers)
    
    def getFeaturesByLocation(self, locus: str, location: LocationRange) \
                              -> list[SequenceFeature]:
        """
        Overrides SequenceFile.getFeaturesByLocation().
        """
        features = []
        with open(self.filename, 'rb') as file:
            for record in Bio.SeqIO.parse(file, format = 'snapgene'):
                if record.name != locus:
                    continue
                
                for feature in record.features:
                    locationRanges = [LocationRange(int(X.start), int(X.end), 
                                                    X.strand < 0) 
                                      for X in feature.location.parts]
                    if any(location.includes(X) or X.includes(location) 
                           for X in locationRanges):
                        features.append(
                            SnapgeneFile.getFeatureFromRaw(feature,record.seq))
        
        return features
    
    def getFeatureGroupByQualifier(self, startValue: str = '', 
                                   stopValue: str = '', name: str = 'label') \
                                  -> list[SequenceRecord]:
        """
        Overrides SequenceFile.getFeatureGroupByQualifier().
        """
        records = []
        with open(self.filename, 'rb') as file:
            for record in Bio.SeqIO.parse(file, format = 'snapgene'):
                features = sorted(record.features, 
                                  key = lambda X: X.location.start)
                features = [SnapgeneFile.getFeatureFromRaw(X, record.seq) 
                            for X in features]
                
                matchedFeatures = []
                for i, feature in enumerate(features):
                    if len(startValue) == 0 and i == 0:
                        matchedFeatures.append(feature)
                        continue
                    
                    if len(stopValue) == 0 and \
                       i > 0 and i == len(record.features) - 1:
                        matchedFeatures.append(feature)
                        break
                    
                    if len(matchedFeatures) == 0 and \
                       any(X == name and startValue in Y 
                           for X, Y in feature.qualifiers.items()):
                        matchedFeatures.append(feature)
                        continue
                    
                    if len(matchedFeatures) > 0 and \
                       any(X == name and stopValue in Y 
                           for X, Y in feature.qualifiers.items()):
                        matchedFeatures.append(feature)
                        break
                    
                    if len(matchedFeatures) > 0:
                        matchedFeatures.append(feature)
                
                # Include the record if it has matched features
                if len(matchedFeatures) > 0:
                    records.append(SequenceRecord(record.name,matchedFeatures))
        
        return records
    
    def getSequencesByQualifier(self, value: str, name: str = 'label') \
                               -> list[SequenceRecord]:
        """
        Overrides SequenceFile.getSequencesByQualifier().
        """
        records = []
        with open(self.filename, 'rb') as file:
            for record in Bio.SeqIO.parse(file, format = 'snapgene'):
                matchedRecord = None
                for feature in record.features:
                    feature = SnapgeneFile.getFeatureFromRaw(feature, 
                                                             record.seq)
                    if any(X == name and value in Y 
                           for X, Y in feature.qualifiers.items()):
                        # Include the matched feature to the record
                        if matchedRecord is None:
                            matchedRecord = SequenceRecord(record.name)
                        matchedRecord.features.append(feature)
                
                # Include the record if it has matched features
                if matchedRecord is not None:
                    records.append(matchedRecord)
        
        return records
