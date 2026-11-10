#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 11:11:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
import os
from pathlib import Path
import tempfile
from infrastructure.file.Annotations import readPartSequence, UnsupportedSequenceData
from .Annotation import SequenceFeature, FeatureSegment, FeatureSource, SourceFile
from .Sequence import PartSequence


class PartSequenceFactory:
    """
    The base class of factories for PartSequence.
    """
    @staticmethod
    def createFromJsonFile(jsonFilename: str) -> PartSequence:
        """
        Create a BaseFunctionality object from a JSON file.

        Parameters
        ----------
        jsonFilename : str
            A string representing the path to a JSON file containing 
            the part sequence.

        Returns
        -------
        PartSequence
            A new PartSequence object.
        """
        with open(jsonFilename, 'r', encoding='utf-8') as jsonFile:
            try:
                data = json.loads(jsonFile.read())
            except json.JSONDecodeError as error:
                raise UnsupportedSequenceData('Stored sequence document is invalid JSON') from error
            return PartSequence.fromDict(data)

    @staticmethod
    def dumpToDataFile(sequence: PartSequence, jsonFilename: str):
        """
        Write functionalities to a data file (TSV).

        Parameters
        ----------
        sequence: PartSequence
            The part sequence to write to file.
        jsonFilename : str
            Path to write the sequence.

        Returns
        -------
        None
        """
        destination = Path(jsonFilename)
        payload = json.dumps(sequence.toDict(), ensure_ascii=False, allow_nan=False)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                             dir=destination.parent, delete=False) as output:
                temporary = Path(output.name)
                output.write(payload)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    
    @staticmethod
    def createFromSequenceFile(filename: str, fileType: str, name: str,
                               qualifierKey: str = 'label', start: int = 0, 
                               insertStart: int = 0, insertStop: int = None, 
                               extraFeatureAsAnnotation = True) \
                              -> PartSequence:
        """
        Create a PartSequence object from a sequence file.

        Parameters
        ----------
        filename : str
            The path to a sequence file containing a part sequence and its 
            annotations (qualifiers).
        fileType : str
            A string of either "genbank" or "snapgene", indicating the type 
            of the sequence file.
        name : str
            The name of the qualifier to register. When the file containing 
            multiple features with a same qualifiers name, only the first 
            matched feature will be extracted.
        qualifierKey : str, optional
            The key of the qualifier associated with the part.
            The default is "label".
        start : int, optional
            The conventional start site (+1 position) along the sequence.
            The default is 0, i.e. the first character in the sequence.
        insertStart : int, optional
            The start position of insert fragment along the sequence, or 
            None if the insert begins at the first character in the sequence.
            The default is 0.
        insertStop : int or NoneType, optional
            The stop position of insert fragment along the sequence, or 
            None if the insert ends at the last character in the sequence.
            The default is None.
        extraFeatureAsAnnotation : bool, optional
            Whether to extract extra features within the range of matched 
            feature as its annotations.
            The default is True.

        Returns
        -------
        PartSequence
            A new PartSequence object.
        """
        parsed = readPartSequence(filename, fileType, name, qualifierKey,
                                  extraFeatureAsAnnotation)
        if parsed is None:
            return PartSequence()
        features = [SequenceFeature(
            label=feature['label'], type=feature['type'], strand=feature['strand'],
            segments=[FeatureSegment(start=s['start'], stop=s['stop']) for s in feature['segments']],
            coordinateSystem=feature['coordinateSystem'], qualifiers=feature['qualifiers'],
            status=feature['status'], source=FeatureSource(**feature['source']))
            for feature in parsed['features']]
        return PartSequence(parsed['sequence'], start, insertStart, insertStop,
                            features=features,
                            sourceFiles=[SourceFile(**source) for source in parsed['sourceFiles']])
