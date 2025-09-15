#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 12:08:11 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Functionality import BaseFunctionality
from .Sequence import PartSequence


class BasePart:
    """
    The base class of genetic parts.
    """
    def __init__(self, ID: int, functionality: BaseFunctionality, 
                 name: str = '', sequence: PartSequence = None, 
                 referenceID: str = ''):
        """
        Initialize a BasePart object.

        Parameters
        ----------
        ID : int
            The identity of the part.
        name : str, optional
            The name of the part. The default is an empty string.
        sequence : PartSequence, optional
            The sequence in the part. The default is None.
        referenceID : str, optional
            The reference identity of the part. The default is an empty string.
        """
        self.ID = ID
        self.functionality = functionality
        self.name = name
        self.sequence = sequence if sequence is not None else PartSequence()
        self.referenceID = referenceID
    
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
               self.referenceID == other.referenceID
