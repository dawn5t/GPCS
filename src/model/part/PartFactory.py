#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 28 17:36:01 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Genbank import GenbankFile
from .FunctionalityFactory import BaseFunctionalityFactory
from .Part import BasePart
from .PartException import \
    PartFunctionalityUnsupportedException, PartNotFoundInFileException
from .Sequence import PartSequence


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
                           start: int = None, referenceID: str = '') \
                          -> BasePart:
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
        start : int, optional
            The conventional start site (+1 position) along the sequence, or 
            None if the first character in each sequence is its start site.
            The default is None.
        referenceID : str, optional
            The unique identifier referred by each sequence in **sequence**, 
            or NoneType if no reference is available.
            The default is an empty string, i.e. no reference is available.

        Returns
        -------
        BasePart
            A new BasePart object.
        """
        if functionality not in BasePartFactory.availableFunctionality():
            raise PartFunctionalityUnsupportedException(functionality)
        
        return BasePart(0, 
                        BaseFunctionalityFactory.createFromName(functionality),
                        name, 
                        PartSequence(sequence, start), 
                        referenceID)
    
    @staticmethod
    def createFromGenbank(genbankFilename: str, functionality: str, name: str, 
                          qualifierKey: str = 'label', start: int = None, 
                          referenceID: str = '') -> list[BasePart]:
        """
        Create a BasePart object from a Genbank file.

        Parameters
        ----------
        genbankFilename : str
            The path to a Genbank file containing a part sequence and its 
            annotations (qualifiers).
        functionality : str
            A string indicating the functionality of the parts to register.
        name : str
            The name of the part to register. When the file containing 
            multiple features with a same qualifiers name, only the first 
            matched feature will be extracted.
        qualifierKey : str, optional
            The key of the qualifier associated with the part.
            The default is "label".
        start : int, optional
            The conventional start site (+1 position) along the sequence, or 
            None if the first character in each sequence is its start site.
            The default is None.
        referenceID : str, optional
            The unique identifier referred by each sequence in **sequence**, 
            or NoneType if no reference is available.
            The default is an empty string, i.e. no reference is available.

        Returns
        -------
        BasePart
            A new BasePart object.
        """
        if functionality not in BasePartFactory.availableFunctionality():
            raise PartFunctionalityUnsupportedException(functionality)
        
        # Extract the part sequence from the GenBank file
        file = GenbankFile(genbankFilename)
        records = file.getSequenceByQualifier(name, qualifierKey)
        if len(records) == 0 or len(records[0].features) == 0:
            raise PartNotFoundInFileException(name)
        sequence = records[0].features[0].sequence
        
        return BasePart(0, 
                        BaseFunctionalityFactory.createFromName(functionality),
                        name, 
                        PartSequence(sequence, start), 
                        referenceID)
