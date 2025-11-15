#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov 15 12:27:27 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class SequenceFeature:
    """
    The container class holding a feature in a record of Sequence file.
    """
    def __init__(self, key: str, direction: str = '', sequence: str = '', 
                 qualifiers: dict[str, str] = None):
        """
        Initialize a SequenceFeature object.

        Parameters
        ----------
        key : str
            The key of the feature.
        direction : str, optional
            The direction of the feature with respect the parent sequence of 
            the associated record.
            The default is an empty string, i.e. unknown direction.
        sequence : str, optional
            The sequence associated with the feature, taking into 
            consideration of the feature direction.
            The default is an empty string, i.e. no associated sequence.
        qualifiers : dict[str, str], optional
            The qualifiers (annotations) associated with the feature.
            The default is None, i.e. no qualifiers.

        Returns
        -------
        None.
        """
        self.key = key
        self.direction = direction
        self.sequence = sequence
        self.qualifiers = qualifiers or dict()

class SequenceRecord:
    """
    The container class holding a record of Sequence file.
    """
    def __init__(self, locus: str, features: list[SequenceFeature] = None):
        """
        Initialize a SequenceRecord object.

        Parameters
        ----------
        locus : str
            The locus of the record.
        features : list[SequenceFeature], optional
            A list of features associated with the record.
            The default is None, i.e. no features.

        Returns
        -------
        None.
        """
        self.locus = locus
        self.features = features or list()

class SequenceFile:
    """
    The class for parsing Sequence files.
    """
    complementDNA = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C'}
    
    def __init__(self, filename: str, delimiter: str = '\t'):
        """
        Initialize a SequenceFile object.

        Parameters
        ----------
        filename : str
            The name of the Sequence file.

        Returns
        -------
        None.
        """
        self.filename = filename
    
    def getFeatureGroupByQualifier(self, startValue: str = '', 
                                   stopValue: str = '', name: str = 'label') \
                                  -> list[SequenceRecord]:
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
        list[SequenceRecord]
            A list of SequenceRecord objects holding the extract feature group 
            from each record in the Sequence file.
        """
        raise NotImplementedError(SequenceFile.getFeatureGroupByQualifier)
    
    def getSequencesByQualifier(self, value: str, name: str = 'label') \
                              -> list[SequenceRecord]:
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
        list[SequenceRecord]
            A list of SequenceRecord objects holding the matched features and 
            corresponding sequences in each record in the Sequence file.
        """
        raise NotImplementedError(SequenceFile.getSequencesByQualifier)
