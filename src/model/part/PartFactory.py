#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 28 17:36:01 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .FunctionalityFactory import BaseFunctionalityFactory
from .Part import BasePart
from .Sequence import PartSequence


class BasePartFactory:
    """
    The base class of factories for BasePart.
    """
    @staticmethod
    def createFromSequence(functionality: str, name: str, sequence: str, 
                           start: int = None, referenceID: str = '') \
                          -> BasePart:
        """
        Create a BasePart object from a sequence string.

        Parameters
        ----------
        functionality : str
            A string of either 'promoter', 'RBS' or 'terminator' indicating 
            the functionality of the parts to register.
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
        return BasePart(0, 
                        BaseFunctionalityFactory.createFromName(functionality),
                        name, 
                        PartSequence(sequence, start), 
                        referenceID)
