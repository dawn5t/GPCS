#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Sep  6 19:59:36 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import Bio.GenBank
import Bio.GenBank.Record


class GenbankFeature:
    """
    The container class holding a feature in a record of GenBank file.
    """
    def __init__(self, key: str, sequence: str, 
                 qualifiers: dict[str, str] = None):
        """
        Initialize a GenbankFeature object.

        Parameters
        ----------
        key : str
            The key of the feature.
        sequence : str
            The sequence associated with the feature.
        qualifiers : dict[str, str], optional
            The qualifiers (annotations) associated with the feature.
            The default is None, i.e. no qualifiers.

        Returns
        -------
        None.
        """
        self.key = key
        self.sequence = sequence
        self.qualifiers = qualifiers or dict()

class GenbankRecord:
    """
    The container class holding a record of GenBank file.
    """
    def __init__(self, locus: str, features: list[GenbankFeature] = None):
        """
        Initialize a GenbankRecord object.

        Parameters
        ----------
        locus : str
            The locus of the record.
        features : list[GenbankFeature], optional
            A list of features associated with the record.
            The default is None, i.e. no features.

        Returns
        -------
        None.
        """
        self.locus = locus
        self.features = features or []

class GenbankFile:
    """
    The class for parsing GenBank files.
    """
    complementDNA = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C'}
    
    def __init__(self, filename: str, delimiter: str = '\t'):
        """
        Initialize a GenbankFile object.

        Parameters
        ----------
        filename : str
            The name of the GenBank file.

        Returns
        -------
        None.
        """
        self.filename = filename
    
    @staticmethod
    def extractSequenceByLocation(sequence: str, location: str) -> str:
        """
        Extract the sequence specified by a location string.

        Parameters
        ----------
        sequence : str
            The complete sequence string.
        location : str
            A string representation of a feature location (1-based).

        Returns
        -------
        str
            The extracted sequence.
        """
        if location.startswith('complement('):
            location = location[11 : -1]
            complement = True
        else:
            complement = False
        
        result = ''
        if 'join(' in location:
            locationRanges = location[5 : -1].split(',')
        else:
            locationRanges = [location]
        for location in locationRanges:
            if '..' in location:
                separatorIndex = location.index('..')
                start = int(location[:separatorIndex])
                stop = int(location[separatorIndex + 2:])
            else:
                start = int(location)
                stop = int(location)
        
            if complement:
                result = \
                    ''.join(GenbankFile.complementDNA[X] 
                            for X in 
                            sequence[stop - 1 : 
                                     (start - 2 if start>1 else None) : -1]) +\
                    result
            else:
                result += sequence[start - 1 : stop]
        
        return result
    
    @staticmethod
    def getFeatureFromRaw(feature: Bio.GenBank.Record.Feature, 
                          sequence: str) -> GenbankFeature:
        """
        Convert a raw feature parsed by BioPython into a GenbankFeature object.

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
        GenbankFeature
            The corresponding GenbankFeature object.
        """
        # Remove the paired quotes in values if any
        qualifiers = {X.key[1 : -1]: 
                      X.value[1 : -1] if X.value[0] == X.value[-1] == '"' 
                      else X.value
                      for X in feature.qualifiers}
        sequence = GenbankFile.extractSequenceByLocation(sequence, 
                                                         feature.location)
        return GenbankFeature(feature.key, sequence, qualifiers)
    
    def getFeatureGroupByQualifier(self, startValue: str = '', 
                                   stopValue: str = '', name: str = 'label') \
                                  -> list[GenbankRecord]:
        """
        Extract groups of features delimited by two features at the beginning 
        and at the end of a linear range.

        Parameters
        ----------
        startValue : str, optional
            The value of a qualifier associated with the feature at 
            the beginning of a linear range.
            The default is an empty string, i.e. extract from the first 
            feature of each record.
        stopValue : str, optional
            The value of a qualifier associated with the feature at 
            the beginning of a linear range.
            The default is an empty string, i.e. extract until the last 
            feature of each record.
        name : str, optional
            The name of a qualifier. The default is 'label'.

        Returns
        -------
        list[GenbankRecord]
            A list of GenbankRecord objects holding the extract feature group 
            from each record in the GenBank file.
        """
        records = []
        with open(self.filename, 'r') as file:
            for record in Bio.GenBank.parse(file):
                matchedFeatures = []
                
                for i, feature in enumerate(record.features):
                    feature = self.getFeatureFromRaw(feature, record.sequence)
                    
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
                    records.append(GenbankRecord(record.locus,matchedFeatures))
        
        return records
    
    def getSequenceByQualifier(self, value: str, name: str = 'label') \
                              -> list[GenbankRecord]:
        """
        Get the sequences associated with a specific qualifier.

        Parameters
        ----------
        value : str
            The value of a qualifier.
        name : str, optional
            The name of a qualifier. The default is 'label'.

        Returns
        -------
        list[GenbankRecord]
            A list of GenbankRecord objects holding the matched features and 
            corresponding sequences in each record in the GenBank file.
        """
        records = []
        with open(self.filename, 'r') as file:
            for record in Bio.GenBank.parse(file):
                matchedRecord = None
                for feature in record.features:
                    feature = self.getFeatureFromRaw(feature, record.sequence)
                    if any(X == name and Y == value 
                           for X, Y in feature.qualifiers.items()):
                        # Include the matched feature to the record
                        if matchedRecord is None:
                            matchedRecord = GenbankRecord(record.locus)
                        matchedRecord.features.append(feature)
                
                # Include the record if it has matched features
                if matchedRecord is not None:
                    records.append(matchedRecord)
        
        return records
