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
        return ClassType.fromDict(json.loads(classData))
    
    def toJSON(self) -> str:
        """
        Serialize the object to a JSON string.

        Returns
        -------
        str
            A JSON string containing the class data.
        """
        return json.dumps(self.toDict())
    
    def getNamespace(self) -> str:
        """
        Get a string representation of the namespace.

        Returns
        -------
        str
            A string representing the namespace.
        """
        return self.namespace

class LinkReference(BaseReference):
    """
    The class for references presented as links (URLs).
    """
    def __init__(self, ID: str, namespace: str = '', 
                 referenceType: str = 'link'):
        """
        Initialize a LinkReference object.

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
            The default is 'link'.

        Returns
        -------
        None.
        """
        super().__init__(ID, namespace, referenceType)
    
    def getNamespace(self) -> str:
        """
        Overrides BaseReference.getNamespace().
        """
        namespace = self.namespace.replace('https://', '')\
                                  .replace('http://', '')\
                                  .replace('ftp://', '')
        trailingIndex = len(namespace) - 1
        while trailingIndex >= 0 and namespace[trailingIndex] in ('/\\:'):
            trailingIndex -= 1
        
        if trailingIndex >= 0:
            return namespace[:trailingIndex + 1]
        return ''
    
    def getURL(self) -> str:
        """
        Get the URL form of the reference.

        Returns
        -------
        str
            A string representing the URL form of the reference.
        """
        return '{}{}'.format(self.namespace, self.ID)

class DOIReferenece(LinkReference):
    """
    The class for references presented as Digital Object Identifier (DOI).
    """
    def __init__(self, ID: str, namespace: str = '', 
                 referenceType: str = 'DOI'):
        """
        Initialize a DOIReferenece object.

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
            The default is 'DOI'.

        Returns
        -------
        None.
        """
        super().__init__(ID, namespace, referenceType)
    
    def getOrganizer(self) -> str:
        """
        Get the organizer code of the DOI.

        Returns
        -------
        str
            A string representing the organizer code.
        """
        if '.' in self.namespace:
            return self.namespace[self.namespace.index('.') + 1 :]
        return ''
    
    def getURL(self) -> str:
        """
        Overrides LinkReference.getURL().
        """
        return 'https://doi.org/{}/{}'.format(self.namespace, self.ID)

class InternalReference(BaseReference):
    """
    The class for references to internal databases of GPCS.
    """
    def __init__(self, ID: str, namespace: str = '', 
                 referenceType: str = 'internal'):
        """
        Initialize a InternalReference object.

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
            The default is 'internal'.

        Returns
        -------
        None.
        """
        super().__init__(ID, namespace, referenceType)

class DatabaseReference(BaseReference):
    """
    The class for references to an external database.
    """
    def __init__(self, ID: str, namespace: str = '', 
                 referenceType: str = 'database', database: str = ''):
        """
        Initialize a DatabaseReference object.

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
            The default is 'database'.
        database : str, optional
            The type of the database. 
            The default is an empty string, i.e. unknown database.

        Returns
        -------
        None.
        """
        super().__init__(ID, namespace, referenceType)
        self.database = database
    
    def __eq__(self, other: object) -> bool:
        """
        Overrides BaseReference.__eq__().
        """
        return super().__eq__(other) and self.database == other.database
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Overrides BaseReference.fromDict().
        """
        newObject = super().fromDict(classData)
        if 'database' in classData:
            newObject.database = classData['database']
        return newObject
    
    def toDict(self) -> dict:
        """
        Overrides BaseReference.toDict().
        """
        return {'ID': self.ID, 'namespace': self.namespace, 
                'referenceType': self.referenceType, 'database': self.database}
    
