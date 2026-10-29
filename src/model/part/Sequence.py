#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 12:03:00 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


from copy import deepcopy
from typing import NamedTuple
from hashlib import sha256
from uuid import uuid4
from .Annotation import (AnnotationSnapshot, FeatureSegment, FeatureSource,
                         LegacyRegion, SequenceFeature, SourceFile)

class RegionAnnotation:
    """
    The container class holding the annotation of a region in a sequence.
    """
    def __init__(self, start: int, stop: int, text: str):
        """
        Initialize a RegionAnnotation object.

        Parameters
        ----------
        start : int
            The start position of the region to annotate.
        stop : int
            The stop position of the region to annotate.
        text : str
            A text annotation for the region.

        Returns
        -------
        None.
        """
        self.start = start
        self.stop = stop
        self.text = text
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return self.__dict__

class RegionView(NamedTuple):
    """Read-only snapshot of one segment; use PartSequence to edit annotations."""
    start: int
    stop: int
    text: str

    def toDict(self) -> dict:
        return LegacyRegion(start=self.start, stop=self.stop, text=self.text)


class PartSequence:
    """
    The container class for part sequences.
    """
    def __init__(self, sequence = '', start = None, 
                 insertStart = 0, insertStop = None, 
                 regions: list[RegionAnnotation] = None,
                 features: list[SequenceFeature] | None = None,
                 featuresVersion: int = 1, sourceFiles: list[SourceFile] | None = None,
                 annotationHistory: list[AnnotationSnapshot] | None = None):
        """
        Initialize a PartSequence object.

        Parameters
        ----------
        sequence : str, optional
            The sequence in the part. The default is an empty string.
        start : int or NoneType, optional
            An integer indicating the conventional start site (+1 position) 
            along the given sequence (0-based).
            The default is None, i.e. the +1 position is not included 
            in the sequence.
        insertStart : int, optional
            An integer indicating the start position of the insert sequence 
            along the given sequence (0-based).
            The default is 0.
        insertStop : int or NoneType, optional
            An integer indicating the stop position of the insert sequence 
            along the given sequence (0-based).
            The default is None, i.e. the last position on *sequence*.
        regions : list[RegionAnnotation] or NoneType, optional
            A list of RegionAnnotation objects holding the annotations of 
            subsequences (regions), or None if no annotation.
            The default is None.

        Returns
        -------
        None.
        """
        self.sequence = self.regularizeSequence(sequence)
        self.start = start
        self.insertStart = insertStart
        self.insertStop = insertStop
        self.featuresVersion = featuresVersion
        self.featureCoordinateSystem = 'zero-based-half-open'
        self.sourceFiles = deepcopy(sourceFiles or [])
        self.annotationHistory = deepcopy(annotationHistory or [])
        self.features: list[SequenceFeature] = []
        if features is not None:
            self.features = deepcopy(features)
        else:
            sequenceHash = self.sequenceSha256 if regions else ''
            for index, region in enumerate(regions or []):
                identity = repr((self.sequence, index, region.start, region.stop, region.text))
                self.features.append(SequenceFeature(
                    id='legacy-' + sha256(identity.encode('utf-8')).hexdigest()[:24],
                    label=region.text, type='legacy', strand=0,
                    segments=[FeatureSegment(start=region.start, stop=region.stop)],
                    coordinateSystem='unknown', qualifiers={}, sequenceSha256=sequenceHash,
                    status='unverified', source=FeatureSource(format='legacy-regions')))

    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseTranscriptionUnit
            A BaseTranscriptionUnit object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.sequence == other.sequence and \
               self.start == other.start and \
               [(r.start, r.stop, r.text) for r in self.regions] == \
               [(r.start, r.stop, r.text) for r in other.regions]
    
    def __getitem__(self, position: int) -> str:
        """
        Get the character at a given position relative to the +1 position.

        Parameters
        ----------
        position : int or slice
            An integer indicating the 0-based position relative to the +1 
            position, or a slice object indicating the start, stop and step 
            of a position range along the part sequence.
        
        Raises
        ------
        IndexError
            Raised when the position is an integer and the index is beyond 
            the defined range of part sequence.
        ValueError
            Raised when the position is of slice type and the step is 0.

        Returns
        -------
        str
            A character at the given position, or a sequence string in 
            the given range.
        """
        totalLength = len(self.sequence)
        
        if isinstance(position, slice):
            if position.step == 0:
                raise ValueError('slice step cannot be zero')
            
            step = 1 if position.step == None else position.step
            start = position.start
            stop = position.stop
            if start == None:
                start = -totalLength if step > 0 else -1
            if stop == None:
                stop = -1 if step > 0 else -totalLength - 1
                
            indexes = range(start, stop, step)
            if self.start == None:
                validIndexes = filter(lambda X: X + totalLength >= 0 and X < 0,
                                      indexes)
            else:
                indexes = [X + self.start for X in indexes]
                validIndexes = filter(lambda X: X > 0 and X < totalLength,
                                      indexes)
            return ''.join(self.sequence[X] for X in validIndexes)
        else:
            if self.start == None:
                # The part contains only upstream sequence
                if position + totalLength >= 0 and position < 0:
                    return self.sequence[position]
            else:
                position += self.start
                if position >= 0 and position < totalLength:
                    return self.sequence[position]
            raise IndexError
    
    def __len__(self) -> int:
        """
        Get the length of the whole sequence of the part.

        Returns
        -------
        int
            The length of the whole sequence.
        """
        return len(self.sequence)
    
    def __str__(self) -> str:
        """
        Get a string representation of the sequence.

        Returns
        -------
        str
            The sequence string.
        """
        return self.sequence
    
    def annotate(self, start: int, stop: int, text: str):
        """
        Add an annotation for a region.

        Parameters
        ----------
        start : int
            The start position of the region to annotate.
        stop : int
            The stop position of the region to annotate.
        text : str
            The text annotation to attach to the region.

        Returns
        -------
        None.
        """
        # Check for the validity of positions
        if (type(start) is not int or type(stop) is not int or
                not 0 <= start < stop <= len(self.sequence)):
            return
        
        # Check for existing annotations
        if any(X.start == start and X.stop == stop and X.text == text 
               for X in self.regions):
            return
        
        self.features.append(SequenceFeature(id=str(uuid4()), label=text, type='manual',
            strand=0, segments=[FeatureSegment(start=start, stop=stop)],
            coordinateSystem=self.featureCoordinateSystem, qualifiers={},
            sequenceSha256=self.sequenceSha256, status='imported', source=FeatureSource(format='manual')))

    
    def _annotationIndex(self, featureID: str) -> int:
        if not isinstance(featureID, str) or not featureID:
            raise ValueError('Annotation ID must be a nonempty string')
        indexes = [index for index, feature in enumerate(self.features)
                   if feature['id'] == featureID]
        if not indexes:
            raise KeyError(featureID)
        if len(indexes) != 1:
            raise ValueError('Annotation ID is ambiguous')
        return indexes[0]

    def editAnnotation(self, featureID: str, *, label: str | None = None,
                       segments: list[FeatureSegment] | None = None, strand: int | None = None,
                       featureType: str | None = None, qualifiers: dict[str, list[str]] | None = None):
        """Edit one complete feature; None leaves a field unchanged.

        ID, origin and sequence binding are preserved. Stale features cannot be
        edited. Coordinate edits require an imported, locally mapped feature;
        editing text never confirms an uncertain location. Invalid input leaves
        both annotations and history untouched.
        """
        index = self._annotationIndex(featureID)
        feature = self.features[index]
        if feature['status'] == 'stale' or feature['sequenceSha256'] != self.sequenceSha256:
            raise ValueError('Cannot edit a stale annotation')
        if segments is not None or strand is not None:
            if (feature['status'] != 'imported' or
                    feature['coordinateSystem'] != self.featureCoordinateSystem):
                raise ValueError('Cannot edit unverified annotation coordinates')
        if label is not None and not isinstance(label, str):
            raise TypeError('Annotation label must be a string')
        if featureType is not None and not isinstance(featureType, str):
            raise TypeError('Annotation type must be a string')
        if strand is not None and (type(strand) is not int or strand not in (-1, 0, 1)):
            raise ValueError('Annotation strand must be -1, 0 or 1')
        if segments is not None:
            if not isinstance(segments, list) or not segments:
                raise ValueError('Annotation segments must be a nonempty list')
            for segment in segments:
                if (not isinstance(segment, dict) or
                        type(segment.get('start')) is not int or
                        type(segment.get('stop')) is not int or
                        not 0 <= segment['start'] < segment['stop'] <= len(self.sequence)):
                    raise ValueError('Annotation segment must be a nonempty local interval')
        if qualifiers is not None:
            if not isinstance(qualifiers, dict) or any(
                    not isinstance(key, str) or not isinstance(values, list) or
                    any(not isinstance(value, str) for value in values)
                    for key, values in qualifiers.items()):
                raise TypeError('Annotation qualifiers must map strings to lists of strings')
        changed = deepcopy(feature)
        if label is not None:
            changed['label'] = label
        if segments is not None:
            changed['segments'] = deepcopy(segments)
        if strand is not None:
            changed['strand'] = strand
        if featureType is not None:
            changed['type'] = featureType
        if qualifiers is not None:
            changed['qualifiers'] = deepcopy(qualifiers)
        if changed == feature:
            return
        self.annotationHistory.append(self.toDictWithoutHistory())
        self.features[index] = changed

    def removeAnnotation(self, featureID: str):
        """Remove one uniquely identified feature, including stale ones, with history."""
        index = self._annotationIndex(featureID)
        self.annotationHistory.append(self.toDictWithoutHistory())
        del self.features[index]

    def insert(self) -> str:
        """
        Get the insert sequence of the part.

        Returns
        -------
        str
            The insert sequence of the part.
        """
        return self.sequence[self.insertStart : self.insertStop]
    
    def upstream(self) -> str:
        """
        Get the upstream sequence (with respect to the start) of the part.

        Returns
        -------
        str
            The upstream sequence of the part.
        """
        if self.start == None:
            return self.sequence
        elif self.start > 0:
            return self.sequence[:self.start] + \
                   '-' * (self.start - len(self.sequence))
        else:
            return ''

    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BasePart object.

        Returns
        -------
        BasePart
            A BasePart object constructed from the given dictionary.
        """
        regions = []
        if 'features' not in classData:
            # Legacy JSON is normalized here; the domain consumes one input type.
            for region in classData.get('regions', []):
                if isinstance(region, dict):
                    if all(key in region for key in ('start', 'stop', 'text')):
                        regions.append(RegionAnnotation(region['start'], region['stop'], region['text']))
                else:
                    regions.append(region)
        return ClassType(sequence=classData.get('sequence', ''),
                         start=classData.get('start'),
                         insertStart=classData.get('insertStart', 0),
                         insertStop=classData.get('insertStop'), regions=regions,
                         features=classData.get('features'),
                         featuresVersion=classData.get('featuresVersion', 1),
                         sourceFiles=classData.get('sourceFiles'),
                         annotationHistory=classData.get('annotationHistory'))

    @property
    def sequenceSha256(self):
        return sha256(self.sequence.encode('ascii')).hexdigest()

    @property
    def regions(self) -> tuple[RegionView, ...]:
        # Legacy coordinates remain unverified and retain their old read API.
        return tuple(RegionView(s['start'], s['stop'], f['label'])
                for f in self.features if f['status'] == 'imported' or (f['status'] == 'unverified' and f['source'].get('format') == 'legacy-regions')
                for s in f['segments'])

    def updateSequence(self, sequence):
        sequence = self.regularizeSequence(sequence)
        if sequence == self.sequence:
            return
        self.annotationHistory.append(self.toDictWithoutHistory())
        self.sequence = sequence
        for feature in self.features:
            feature['status'] = 'stale'

    def toDictWithoutHistory(self) -> AnnotationSnapshot:
        return AnnotationSnapshot(sequence=self.sequence, start=self.start,
                    insertStart=self.insertStart, insertStop=self.insertStop,
                    regions=[r.toDict() for r in self.regions],
                    featuresVersion=self.featuresVersion, features=deepcopy(self.features),
                    featureCoordinateSystem=self.featureCoordinateSystem,
                    sequenceSha256=self.sequenceSha256, sourceFiles=deepcopy(self.sourceFiles))

    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return dict(self.toDictWithoutHistory(),
                    annotationHistory=deepcopy(self.annotationHistory))

    def replace(self, sequence: str, start: int = 0, stop = None):
        """
        Replace a specific region of the part with a given sequence.

        Parameters
        ----------
        sequence : str
            A sequence string to replace the original sequence of the part.
        start : int, optional
            An integer indicating the start position of the region to replace. 
            The default is 0.
        stop : int or NoneType, optional
            An integer indicating the stop position of the region to replace, 
            or None if the whole part should be replaced. 
            The default is None.

        Returns
        -------
        None.
        """
        if stop == None:
            stop = len(self.sequence)
        
        sequence = self.regularizeSequence(sequence)
        lengthDifference = len(sequence) + start - stop
        oldStart = self.start
        self.updateSequence(self.sequence[:start] + sequence + self.sequence[stop:])
        if oldStart is not None and oldStart >= stop:
            self.start = oldStart + lengthDifference

    @staticmethod
    def regularizeSequence(sequence: str) -> str:
        """
        Regularize a sequence string with following operations:
            - Remove white spaces
            - Capitalize all characters 

        Parameters
        ----------
        sequence : str
            A sequence string.

        Returns
        -------
        str
            The regularized sequence string.
        """
        return ''.join(X.upper() if X not in ' \t\n\r\v\f' else '' 
                       for X in sequence)
