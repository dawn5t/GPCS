#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Sep  6 19:59:36 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import Bio.GenBank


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
        
        if '..' in location:
            separatorIndex = location.index('..')
            start = int(location[:separatorIndex])
            stop = int(location[separatorIndex + 2:])
        else:
            start = int(location)
            stop = int(location)
        
        if complement:
            return ''.join(GenbankFile.complementDNA[X] 
                           for X in 
                           sequence[stop - 1 : 
                                    (start - 2 if start>1 else None) : -1])
        return sequence[start - 1 : stop]
    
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
            A list of GenbankRecord holding the matched features and 
            corresponding sequences in each record in the GenBank file.
        """
        records = []
        with open(self.filename, 'r') as file:
            for record in Bio.GenBank.parse(file):
                matchedRecord = None
                for feature in record.features:
                    matchedFeature = None
                    for qualifier in feature.qualifiers:
                        # Remove the paired quotes in values if any
                        if qualifier.value[0] == qualifier.value[-1] == '"':
                            qualifier.value = qualifier.value[1 : -1]
                        
                        # Compare the qualifier with the queried name and value
                        if qualifier.key[1 : - 1] == name and \
                           qualifier.value == value:
                            if matchedRecord is None:
                                matchedRecord = GenbankRecord(record.locus)
                            if matchedFeature is None:
                                sequence = self.extractSequenceByLocation(
                                            record.sequence, feature.location)
                                matchedFeature = GenbankFeature(feature.key, 
                                                                sequence)
                            matchedFeature.qualifiers[name] = value
                    if matchedFeature is not None:
                        matchedRecord.features.append(matchedFeature)
                if matchedRecord is not None:
                    records.append(matchedRecord)
        
        return records
