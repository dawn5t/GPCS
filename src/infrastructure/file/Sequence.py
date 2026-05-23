#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov 15 12:27:27 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class LocationRange:
    """
    The container class holding the location of a feature in a record of 
    sequence file.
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
    
    def __eq__(self, other: "LocationRange") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : LocationRange
            A LocationRange object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.start == other.start and \
               self.stop == other.stop and \
               self.complement == other.complement
    
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash((self.start, self.stop, self.complement))
    
    def includes(self, other: "LocationRange") -> bool:
        """
        Determine if another location range is included in the range.

        Parameters
        ----------
        other : LocationRange
            A location range to compare with.

        Returns
        -------
        bool
            Whether the given range is included in the current range.
        """
        return self.start <= other.start and self.stop >= other.stop

class QualifierValue:
    """
    The container class holding the value of a qualifier associated with 
    a feature in a record of Sequence file.
    """
    def __init__(self, value: str = '', values: list[str] = None):
        """
        Initialize a QualifierValue object.

        Parameters
        ----------
        value : str, optional
            A string representing the single value of the qualifier.
            The default is an empty string.
        values : list[str] or NoneType, optional
            A list of strings representing the compound values associated with 
            the qualifier, or None if no compound values.
            The default is None.

        Returns
        -------
        None.
        """
        self.value = value
        self.values = values
    
    def __contains__(self, other: object) -> bool:
        """
        Check if the qualifier value contains another object.

        Parameters
        ----------
        other : object
            A object to check.

        Returns
        -------
        bool
            Whether the qualifier value contains the given object.
        """
        return ((self.values is None or len(self.value) > 0) and 
                self.value == other or \
                self.values is not None and other in self.values)
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : object
            Another object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.value == other.value and \
               self.values == other.values
   
    def __str__(self) -> str:
        """
        Get a string representation of the qualifier value.

        Returns
        -------
        str
            A string representing the qualifier value.
        """
        if self.values is None or len(self.values) == 0:
            return self.value
        if self.value in self.values:
            return ';'.join(self.values)
        return '{}{}'.format('{};'.format(self.value) if len(self.value) > 0 
                             else '', 
                             ';'.join(self.values))

class SequenceFeature:
    """
    The container class holding a feature in a record of Sequence file.
    """
    def __init__(self, key: str, location: list[LocationRange] = None, 
                 direction: str = '', sequence: str = '', 
                 qualifiers: dict[str, QualifierValue] = None):
        """
        Initialize a SequenceFeature object.

        Parameters
        ----------
        key : str
            The key of the feature.
        location : set[LocationRange] or NoneType, optional
            The location ranges covered by the feature, or None if its 
            location is unknown.
            The default is None.
        direction : str, optional
            The overall direction of the feature with respect the parent 
            sequence of the associated record.
            The default is an empty string, i.e. unknown direction.
        sequence : str, optional
            The sequence associated with the feature, taking into 
            consideration of the feature direction.
            The default is an empty string, i.e. no associated sequence.
        qualifiers : dict[str, QualifierValue], optional
            The qualifiers (annotations) associated with the feature.
            The default is None, i.e. no qualifiers.

        Returns
        -------
        None.
        """
        self.key = key
        self.location = location or list()
        self.direction = direction
        self.sequence = sequence
        self.qualifiers = qualifiers or dict()
    
    def __eq__(self, other: "SequenceFeature") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : SequenceFeature
            A SequenceFeature object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               set(self.location) == set(other.location) and \
               self.direction == other.direction and \
               self.sequence == other.sequence and \
               self.qualifiers == other.qualifiers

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
    
    @staticmethod
    def extractSequenceByLocations(sequence: str, 
                                   locationRanges: list[LocationRange]) -> str:
        """
        Extract the sequence specified by a location string.

        Parameters
        ----------
        sequence : str
            The complete sequence string.
        locationRanges: list[LocationRange]
            A list of LocationRange objects representing the location 
            ranges of a feature (1-based).

        Returns
        -------
        str
            The extracted sequence.
        """
        return ''.join(''.join(SequenceFile.complementDNA[X] 
                               for X in sequence[X.stop - 1 : 
                                                 (X.start - 2 if X.start > 1 
                                                  else None) : -1]) 
                       if X.complement
                       else sequence[X.start - 1 : X.stop] 
                       for X in locationRanges)
    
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
    
    def getFeaturesByLocation(self, locus: str, location: LocationRange) \
                             -> list[SequenceFeature]:
        """
        Extract features from a specific record delimited by a linear range.

        Parameters
        ----------
        locus : str
            A string indicating the locus of the record to search.
        location : LocationRange
            A LocationRange object indicating the range within which 
            the features shall be extracted.

        Returns
        -------
        list[SequenceRecord]
            A list of SequenceRecord objects holding the features extracted 
            from the given record.
        """
        raise NotImplementedError(SequenceFile.getFeaturesByLocation)
     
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
