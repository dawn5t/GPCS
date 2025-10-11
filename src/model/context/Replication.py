#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:10:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from .Context import BaseContext
from .Unit import ReplicationUnit


class ReplicationalContext(BaseContext):
    """
    The container class for replicational context of genetic parts.
    """
    def __init__(self, ID: int, host: str, unit: ReplicationUnit, 
                 name: str = '', references: ReferenceList = None):
        """
        Initialize a ReplicationalContext object.

        Parameters
        ----------
        ID : int
            The identity of the context.
        host : str
            The name of the species that transcribes genetic parts.
        unit: ReplicationUnit
            The core unit of replication in the context.
        name : str, optional
            The name of the context. The default is an empty string.
        references : ReferenceList or NoneType, optional
            A list of references to the context, or None if no known reference.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(ID, 'replication', host, name, references, unit)
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a ReplicationalContext object.

        Returns
        -------
        ReplicationalContext
            A ReplicationalContext object constructed from the given 
            dictionary.
        """
        newObject = ClassType(classData['ID'], classData['host'], 
                              ReplicationUnit.fromDict(classData['unit']))
        if 'name' in classData:
            newObject.name = classData['name']
        if 'references' in classData:
            newObject.references = \
                ReferenceList.fromDict(classData['references'])
        
        return newObject
