#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Feb  7 11:31:25 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json


class MetadataEntry:
    """
    The base container class for metadata entry of templates
    """
    def __init__(self, name: str, mandatory = False, defaultValue = None):
        """
        Initialize a MetadataEntry object.

        Parameters
        ----------
        name : str
            The unique name of the entry.
        mandatory : str, optional
            Whether the entry is mandatory. The default is False.
        defaultValue : object or NoneType, optional
            The default value of the entry if not mandatory. 
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.mandatory = mandatory
        self.defaultValue = defaultValue
    
    @classmethod
    def fromDict(ClassType, classData: dict) -> "MetadataEntry":
        """
        Deserialize a dictionary to a MetadataEntry object.

        Returns
        -------
        MetadataEntry
            A MetadataEntry object constructed from the given dictionary.
        """
        newObject = ClassType(classData['name'])
        if 'mandatory' in classData:
            newObject.mandatory = classData['mandatory']
        if 'defaultValue' in classData:
            newObject.defaultValue = classData['defaultValue']
       
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'name': self.name, 'mandatory': self.mandatory, 
                'defaultValue': self.defaultValue}

class MetadataList:
    """
    The container class for a collection of metadata entries.
    """
    def __init__(self, entries: list[MetadataEntry]):
        """
        Initialize a MetadataList object.

        Parameters
        ----------
        entries : list[MetadataEntry]
            A list of MetadataEntry object to include in the collection.

        Returns
        -------
        None.
        """
        self.entries = entries
    
    def __iter__(self) -> object:
        """
        Get an iterator for the entries in the collection.
        
        Returns
        -------
        object
            An iterator for the metadata entry.
        """
        return iter(self.entries)
    
    def getByName(self, name: int) -> MetadataEntry:
        """
        Get an entry in the collection by its name.

        Parameters
        ----------
        name : int
            The name of an entry in the collection.

        Returns
        -------
        MetadataEntry
            The metadata entry of the specified identity.
        """
        return next(iter(X for X in self.entries if X.name == name))
    
    @classmethod
    def fromJSON(ClassType, classData: str) -> "MetadataList":
        """
        Deserialize a JSON string to a MetadataList object.

        Returns
        -------
        ReferenceList
            A ReferenceList object constructed from the given JSON string.
        """
        return ClassType([MetadataEntry.fromDict(X) 
                          for X in json.loads(classData)])
    
    def toJSON(self) -> str:
        """
        Serialize the object to a JSON string.

        Returns
        -------
        str
            A JSON string containing the class data.
        """
        return json.dumps([X.toDict() for X in self.entries])
