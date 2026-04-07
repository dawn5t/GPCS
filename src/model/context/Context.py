#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 10:41:24 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from .Unit import BaseUnit


class BaseContext:
    """
    The base container class for genetic context of genetic parts.
    """
    def __init__(self, ID: int, contextType: str, host: str, 
                 name: str = '', references: ReferenceList = None, 
                 unit: BaseUnit = None):
        """
        Initialize a BaseContext object.

        Parameters
        ----------
        ID : int
            The identity of the context.
        contextType : str
            The type of the context.
        host : str
            The name of the species that bears genetic parts.
        name : str, optional
            The name of the context. The default is an empty string.
        references : ReferenceList or NoneType, optional
            A list of references to the context, or None if no known reference.
            The default is None.
        unit : BaseUnit, optional
            The root component in the context.
            The default is None, i.e. the information about genetic components 
            in the context is not available.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.contextType = contextType
        self.host = host
        self.name = name
        self.references = references or ReferenceList()
        self.unit = unit
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseContext
            A BaseContext object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.contextType == other.contextType and \
               self.host == other.host and \
               self.name == other.name and \
               self.references == other.references and \
               self.unit == other.unit
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BaseContext object.

        Returns
        -------
        BaseContext
            A BaseContext object constructed from the given dictionary.
        """
        newObject = ClassType(classData['ID'], classData['contextType'], 
                              classData['host'])
        if 'name' in classData:
            newObject.name = classData['name']
        if 'references' in classData:
            newObject.references = \
                ReferenceList.fromDict(classData['references'])
        if 'unit' in classData:
            newObject.unit = BaseUnit.fromDict(classData['unit'])
       
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'ID': self.ID, 'contextType': self.contextType, 
                'host': self.host, 'name': self.name, 
                'references': self.references.toDict(), 
                'unit': None if self.unit is None else self.unit.toDict()}
