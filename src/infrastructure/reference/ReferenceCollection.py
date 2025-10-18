#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Sep 23 16:58:21 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from .Reference import BaseReference
from .ReferenceFactory import BaseReferenceFactory


class ReferenceList:
    """
    The container class for a list of non-redundant references.
    """
    def __init__(self, references: list[BaseReference] = None):
        """
        Initialize a ReferenceList object.

        Parameters
        ----------
        references : list[BaseReference] or NoneType, optional
            A list of BaseReference object holding the references to 
            identifiable objects, or None if no associated reference.

        Returns
        -------
        None.
        """
        if references is None:
            references = []
        self.references = []
        for reference in references:
            if reference not in self.references:
                self.references.append(reference)
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : ReferenceList
            A ReferenceList object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.references == other.references
    
    def __iter__(self) -> object:
        """
        Get an iterator for the reference items in the list.
        
        Returns
        -------
        object
            An iterator for the references.
        """
        return iter(self.references)
    
    def __len__(self) -> int:
        """
        Get the number of reference items in the list.

        Returns
        -------
        int
            The total number of references.
        """
        return len(self.references)
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a ReferenceList object.

        Returns
        -------
        ReferenceList
            A ReferenceList object constructed from the given dictionary.
        """
        return ClassType([BaseReferenceFactory.createFromDict(X) 
                          for X in classData])
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return [X.toDict() for X in self.references]
    
    @classmethod
    def fromJSON(ClassType, classData: str):
        """
        Deserialize a JSON string to a ReferenceList object.

        Returns
        -------
        ReferenceList
            A ReferenceList object constructed from the given JSON string.
        """
        return ClassType([BaseReferenceFactory.createFromDict(X) 
                          for X in json.loads(classData)])
    
    def toJSON(self) -> dict:
        """
        Serialize the object to a JSON string.

        Returns
        -------
        str
            A JSON string containing the class data.
        """
        return '[{}]'.format(','.join(X.toJSON() for X in self.references))
    
    @classmethod
    def fromIDs(ClassType, IDs: list[str], namespace: str = '', 
                referenceType: str = ''):
        """
        Create a ReferenceList object from a list of identifiers.

        Parameters
        ----------
        IDs : list[str]
            The identity of a list of referred objects.
        namespace : str, optional
            The common namespace of the referred objects.
            The default is an empty string, i.e. the referred object is in 
            the same namespace as the referring object.
        referenceType : str, optional
            The type of the reference. 
            The default is an empty string, i.e. the reference type is unknown.

        Returns
        -------
        None.
        """
        IDs = sorted(set(IDs), key = lambda X: IDs.index(X))
        return ClassType([BaseReference(X, namespace, referenceType) 
                          for X in IDs])
