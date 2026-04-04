#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 12:08:11 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from .Functionality import BaseFunctionality
from .Sequence import PartSequence


class BasePart:
    """
    The base class of genetic parts.
    """
    def __init__(self, ID: int, functionality: BaseFunctionality, 
                 name: str = '', note: str = '', sequence: PartSequence = None,
                 references: ReferenceList = None):
        """
        Initialize a BasePart object.

        Parameters
        ----------
        ID : int
            The identity of the part.
        name : str, optional
            The name of the part. The default is an empty string.
        note : str, optional
            The text note for the part. The default is an empty string.
        sequence : PartSequence, optional
            The sequence in the part. The default is None.
        references : ReferenceList or NoneType, optional
            A list of references to the part, or None if no known reference.
            The default is None.
        """
        self.ID = ID
        self.functionality = functionality
        self.name = name
        self.note = note
        self.sequence = sequence if sequence is not None else PartSequence()
        self.references = references or ReferenceList()
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BasePart
            A BasePart object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.name == other.name and \
               self.sequence == other.sequence and \
               self.references == other.references
