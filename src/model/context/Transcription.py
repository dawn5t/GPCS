#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:10:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Context import BaseContext
from .Unit import TranscriptionUnit


class TranscriptionalContext(BaseContext):
    """
    The container class for transcriptional context of genetic parts.
    """
    def __init__(self, ID: int, host: str, unit: TranscriptionUnit, 
                 name: str = '', referenceID: str = ''):
        """
        Initialize a TranscriptionalContext object.

        Parameters
        ----------
        ID : int
            The identity of the context.
        host : str
            The name of the species that transcribes genetic parts.
        unit: TranscriptionUnit
            The core unit of transcription in the context.
        name : str, optional
            The name of the context. The default is an empty string.
        referenceID : str, optional
            The reference identity of the context.
            The default is an empty string.

        Returns
        -------
        None.
        """
        super().__init__(ID, 'transcription', host, name, referenceID, unit)
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : TranscriptionalContext
            A TranscriptionalContext object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return super().__eq__(other) and \
               isinstance(other, TranscriptionalContext) 
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a TranscriptionalContext object.

        Returns
        -------
        TranscriptionalContext
            A TranscriptionalContext object constructed from the given 
            dictionary.
        """
        newObject = ClassType(classData['ID'], classData['host'], 
                              TranscriptionUnit.fromDict(classData['unit']))
        if 'name' in classData:
            newObject.name = classData['name']
        if 'referenceID' in classData:
            newObject.referenceID = classData['referenceID']
        
        return newObject
