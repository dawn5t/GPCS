#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:42:05 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Context import BaseContext
from .Unit import TranslationUnit


class TranslationalContext(BaseContext):
    """
    The container class for translational context of genetic parts.
    """
    def __init__(self, ID: int, host: str, unit: TranslationUnit, 
                 name: str = '', referenceID: str = ''):
        """
        Initialize a TranslationalContext object.

        Parameters
        ----------
        ID : int
            The identity of the context.
        host : str
            The name of the species that translate RNAs.
        unit: TranslationUnit
            The core unit of translation in the context.
        name : str, optional
            The name of the context. The default is an empty string.
        referenceID : str, optional
            The reference identity of the context.
            The default is an empty string.

        Returns
        -------
        None.
        """
        super().__init__(ID, 'translation', host, name, referenceID, unit)
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : TranslationalContext
            A TranslationalContext object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return super().__eq__(other) and \
               isinstance(other, TranslationalContext)
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a TranslationalContext object.

        Returns
        -------
        TranslationalContext
            A TranslationalContext object constructed from the given 
            dictionary.
        """
        newObject = ClassType(classData['ID'], classData['host'], 
                              TranslationUnit.fromDict(classData['unit']))
        if 'name' in classData:
            newObject.name = classData['name']
        if 'referenceID' in classData:
            newObject.referenceID = classData['referenceID']
        
        return newObject
