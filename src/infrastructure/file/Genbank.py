#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Sep  6 19:59:36 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import Bio.GenBank
import Bio.GenBank.Record
from .Sequence import SequenceFeature, SequenceRecord, SequenceFile


class GenbankLocationRange:
    """
    The container class holding the location of a feature in a record of 
    GenBank file.
    """
    def __init__(self, start: int, stop: int, complement: bool = False):
        """
        Initialize a GenbankLocation object.

        Parameters
        ----------
        start : int
            The index of the start position of the range (1-based).
        stop : int
            The index of the stop position of the range (1-based).
        complement : bool, optional
            Whether the feature is on the reverse (complement) strand.
            The default is False.

        Returns
        -------
        None.
        """
        self.start = start
        self.stop = stop
        self.complement = complement

class GenbankFile(SequenceFile):
    """
    The class for parsing GenBank files.
    """
    @staticmethod
    def extractLocationRanges(location: str) -> list[GenbankLocationRange]:
        """
        Extract the location range from a location string.

        Parameters
        ----------
        location : str
            A string representation of a feature location (1-based).

        Returns
        -------
        list[GenbankLocationRange]
            A list of GenbankLocationRange objects representing the extracted 
            location ranges.
        """
        if len(location) == 0:
            return []
        
        if location.startswith('complement('):
            location = location[11 : -1]
            complement = True
        else:
            complement = False
        
        if 'join(' in location:
            locationRanges = location[5 : -1].split(',')
        else:
            locationRanges = [location]
        
        results = []
        for location in locationRanges:
            if '..' in location:
                separatorIndex = location.index('..')
                start = int(location[:separatorIndex])
                stop = int(location[separatorIndex + 2:])
            else:
                start = int(location)
                stop = int(location)
            results.append(GenbankLocationRange(start, stop, complement))
        return results
    
    @staticmethod
    def extractSequenceByLocations(sequence: str, 
                                   locationRanges: list[GenbankLocationRange])\
                                 -> str:
        """
        Extract the sequence specified by a location string.

        Parameters
        ----------
        sequence : str
            The complete sequence string.
        locationRanges: list[GenbankLocationRange]
            A list of GenbankLocationRange objects representing the location 
            ranges of a feature (1-based).

        Returns
        -------
        str
            The extracted sequence.
        """
        return ''.join(''.join(GenbankFile.complementDNA[X] 
                               for X in sequence[X.stop - 1 : 
                                                 (X.start - 2 if X.start > 1 
                                                  else None) : -1]) 
                       if X.complement
                       else sequence[X.start - 1 : X.stop] 
                       for X in locationRanges)
    
    @staticmethod
    def getFeatureFromRaw(feature: Bio.GenBank.Record.Feature, 
                          sequence: str) -> SequenceFeature:
        """
        Convert a raw feature parsed by BioPython into a SequenceFeature 
        object.

        Parameters
        ----------
        feature : Bio.GenBank.Record.Feature
            A Bio.GenBank.Record.Feature object representing a feature 
            associated with a record in Genbank File.
        sequence: str
            A string representing the sequence associated with the parent 
            record of the feature.

        Returns
        -------
        SequenceFeature
            The corresponding SequenceFeature object.
        """
        # Remove the paired quotes in values if any
        locationRanges = GenbankFile.extractLocationRanges(feature.location)
        if len(locationRanges) == 0:
            return SequenceFeature('')
        
        sequence = GenbankFile.extractSequenceByLocations(sequence, 
                                                          locationRanges)
        qualifiers = {X.key[1 : -1]: 
                      X.value[1 : -1] if X.value[0] == X.value[-1] == '"' 
                      else X.value
                      for X in feature.qualifiers}
        return SequenceFeature(feature.key, 
                               '-' if locationRanges[0].complement else '+', 
                               sequence, qualifiers)
    
    def getFeatureGroupByQualifier(self, startValue: str = '', 
                                   stopValue: str = '', name: str = 'label') \
                                  -> list[SequenceRecord]:
        """
        Overrides SequenceFile.getFeatureGroupByQualifier().
        """
        records = []
        with open(self.filename, 'r') as file:
            for record in Bio.GenBank.parse(file):
                featureLocationRanges = [self.extractLocationRanges(X.location)
                                         for X in record.features]
                featureStartPositions = [min(Y.start for Y in X) if len(X) > 0 
                                         else None 
                                         for X in featureLocationRanges]
                featureOrders = sorted(range(0, len(featureStartPositions)), 
                                       key = lambda i:featureStartPositions[i])
                features = [GenbankFile.getFeatureFromRaw(record.features[i], 
                                                          record.sequence) 
                            for i in featureOrders]
                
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
                       any(X == name and Y == startValue 
                           for X, Y in feature.qualifiers.items()):
                        matchedFeatures.append(feature)
                        continue
                    
                    if len(matchedFeatures) > 0 and \
                       any(X == name and Y == stopValue 
                           for X, Y in feature.qualifiers.items()):
                        matchedFeatures.append(feature)
                        break
                    
                    if len(matchedFeatures) > 0:
                        matchedFeatures.append(feature)
                
                # Include the record if it has matched features
                if len(matchedFeatures) > 0:
                    records.append(SequenceRecord(record.locus, 
                                                  matchedFeatures))
        
        return records
    
    def getSequencesByQualifier(self, value: str, name: str = 'label') \
                               -> list[SequenceRecord]:
        """
        Overrides SequenceFile.getSequencesByQualifier().
        """
        records = []
        with open(self.filename, 'r') as file:
            for record in Bio.GenBank.parse(file):
                matchedRecord = None
                for feature in record.features:
                    feature = GenbankFile.getFeatureFromRaw(feature, 
                                                            record.sequence)
                    if any(X == name and Y == value 
                           for X, Y in feature.qualifiers.items()):
                        # Include the matched feature to the record
                        if matchedRecord is None:
                            matchedRecord = SequenceRecord(record.locus)
                        matchedRecord.features.append(feature)
                
                # Include the record if it has matched features
                if matchedRecord is not None:
                    records.append(matchedRecord)
        
        return records
