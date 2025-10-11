#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Sep 23 16:29:34 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json


class BaseReference:
    """
    The base class for references to identifiable objects.
    """
    def __init__(self, ID: str, namespace: str = '', referenceType: str = ''):
        """
        Initialize a BaseReference object.

        Parameters
        ----------
        ID : str
            The identity of the referred object within a namespace.
        namespace : str, optional
            The parent namespace of the referred object.
            The default is an empty string, i.e. the referred object is in 
            the same namespace as the referring object.
        referenceType : str, optional
            The type of the reference. 
            The default is an empty string, i.e. the reference type is unknown.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.namespace = namespace
        self.referenceType = referenceType
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseReference
            A BaseReference object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.ID == other.ID and \
               self.namespace == other.namespace and \
               self.referenceType == other.referenceType
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BaseReference object.

        Returns
        -------
        BaseReference
            A BaseReference object constructed from the given dictionary.
        """
        newObject = ClassType(classData['ID'], classData['namespace'], 
                              classData['referenceType'])
        if 'namespace' in classData:
            newObject.namespace = classData['namespace']
        if 'referenceType' in classData:
            newObject.referenceType = classData['referenceType']
       
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'ID': self.ID, 'namespace': self.namespace, 
                'referenceType': self.referenceType}
    
    @classmethod
    def fromJSON(ClassType, classData: str):
        """
        Deserialize a JSON string to a BaseReference object.

        Returns
        -------
        BaseReference
            A BaseReference object constructed from the given JSON string.
        """
        return BaseReference.fromDict(json.loads(classData))
    
    def toJSON(self) -> str:
        """
        Serialize the object to a JSON string.

        Returns
        -------
        str
            A JSON string containing the class data.
        """
        return json.dumps(self.toDict())
