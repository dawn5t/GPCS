#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Sep  6 19:59:36 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import Bio.GenBank
import Bio.GenBank.Record
from .Sequence import \
    LocationRange, QualifierValue, SequenceFeature, SequenceRecord, \
    SequenceFile


class GenbankFile(SequenceFile):
    """
    The class for parsing GenBank files.
    """
    @staticmethod
    def extractLocationRanges(location: str) -> list[LocationRange]:
        """
        Extract the location range from a location string.

        Parameters
        ----------
        location : str
            A string representation of a feature location (1-based).

        Returns
        -------
        list[LocationRange]
            A list of LocationRange objects representing the extracted 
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
            results.append(LocationRange(start, stop, complement))
        return results
    
    @staticmethod
    def regularizeQualifierValue(value: str) -> str:
        """
        Regularize a qualifier value with following operations:
            - Remove wrapping quotes
            - Remove leading and trailing white spaces

        Parameters
        ----------
        value : str
            A value of a qualifier.

        Returns
        -------
        str
            The regularized qualifier value.
        """
        if value[0] == value[-1] == '"':
            value = value[1 : -1]
        return value.strip()
    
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
        
        direction = '-' if locationRanges[0].complement else '+', 
        sequence = GenbankFile.extractSequenceByLocations(sequence, 
                                                          locationRanges)
        qualifierKeys = set(X.key for X in feature.qualifiers)
        qualifierValues = [[GenbankFile.regularizeQualifierValue(Y.value) 
                            for Y in feature.qualifiers if Y.key == X] 
                           for X in qualifierKeys]
        qualifiers = {X[1 : -1]: 
                      QualifierValue(value = Y[0] if len(Y) == 1 else '', 
                                     values = Y if len(Y) > 0 else None) 
                      for X, Y in zip(qualifierKeys, qualifierValues)}
        return SequenceFeature(feature.key, locationRanges, direction, 
                               sequence, qualifiers)
    
    def getFeaturesByLocation(self, locus: str, location: LocationRange) \
                              -> list[SequenceFeature]:
        """
        Overrides SequenceFile.getFeaturesByLocation().
        """
        features = []
        with open(self.filename, 'r') as file:
            for record in Bio.GenBank.parse(file):
                if record.locus != locus:
                    continue
                
                for feature in record.features:
                    locationRanges = self.extractLocationRanges(feature.
                                                                location)
                    if any(location.includes(X) for X in locationRanges):
                        features.append(
                            GenbankFile.getFeatureFromRaw(feature, 
                                                          record.sequence))
        
        return features
    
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
                    if any(X == name and value in Y 
                           for X, Y in feature.qualifiers.items()):
                        # Include the matched feature to the record
                        if matchedRecord is None:
                            matchedRecord = SequenceRecord(record.locus)
                        matchedRecord.features.append(feature)
                
                # Include the record if it has matched features
                if matchedRecord is not None:
                    records.append(matchedRecord)
        
        return records
