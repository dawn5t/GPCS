#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 28 17:36:01 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from .FunctionalityFactory import BaseFunctionalityFactory
from .Part import BasePart
from .PartException import \
    PartFunctionalityUnsupportedException, PartNotFoundInFileException
from .Sequence import PartSequence
from .SequenceFactory import PartSequenceFactory


class BasePartFactory:
    """
    The base class of factories for BasePart.
    """
    @staticmethod
    def availableFunctionality() -> list[str]:
        """
        Get the supported functionality of genetic parts.

        Returns
        -------
        list[str]
            A list of string representing the supported functionalities.
        """
        return BaseFunctionalityFactory.availableFunctionality()
    
    @staticmethod
    def createFromSequence(functionality: str, name: str, sequence: str, 
                           note: str = '', start: int = 0, 
                           insertStart: int = 0, insertStop: int = None, 
                           references: ReferenceList = None) -> BasePart:
        """
        Create a BasePart object from a sequence string.

        Parameters
        ----------
        functionality : str
            A string indicating the functionality of the parts to register.
        name : str
            The name of the part.
        sequence : str
            The sequence of the part.
        note : str, optional
            The text note for the part. The default is an empty string.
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
        references : ReferenceList or NoneType, optional
            A list of references to the part, or None if no known reference.
            The default is None.

        Returns
        -------
        BasePart
            A new BasePart object.
        """
        if functionality not in BasePartFactory.availableFunctionality():
            raise PartFunctionalityUnsupportedException(functionality)
        
        return BasePart(0, 
                        BaseFunctionalityFactory.createFromName(functionality),
                        name, note, 
                        PartSequence(sequence, start, insertStart, insertStop),
                        references)
    
    @staticmethod
    def createFromSequenceFile(filename: str, fileType: str, 
                               functionality: str, name: str, note: str = '', 
                               qualifierKey: str = 'label', start: int = 0, 
                               insertStart: int = 0, insertStop: int = None, 
                               extraFeatureAsAnnotation = True, 
                               references: ReferenceList = None) \
                              -> BasePart:
        """
        Create a BasePart object from a sequence file.

        Parameters
        ----------
        filename : str
            The path to a sequence file containing a part sequence and its 
            annotations (qualifiers).
        fileType : str
            A string of either "genbank" or "snapgene", indicating the type 
            of the sequence file.
        functionality : str
            A string indicating the functionality of the parts to register.
        name : str
            The name of the part to register. When the file containing 
            multiple features with a same qualifiers name, only the first 
            matched feature will be extracted.
        note : str, optional
            The text note for the part. The default is an empty string.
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
        references : ReferenceList or NoneType, optional
            A list of references to the part, or None if no known reference.
            The default is None.

        Returns
        -------
        BasePart
            A new BasePart object.
        """
        if functionality not in BasePartFactory.availableFunctionality():
            raise PartFunctionalityUnsupportedException(functionality)
        
        sequence = PartSequenceFactory.createFromSequenceFile(
                                        filename, fileType, name, qualifierKey,
                                        start, insertStart, insertStop, 
                                        extraFeatureAsAnnotation)
        if len(sequence) == 0:
            raise PartNotFoundInFileException(name)
        
        return BasePart(0, 
                        BaseFunctionalityFactory.createFromName(functionality),
                        name, note, sequence, references)
