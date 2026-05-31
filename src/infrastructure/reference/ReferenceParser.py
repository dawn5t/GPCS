#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Nov 19 18:37:02 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Reference import \
    BaseReference, LinkReference, DOIReferenece, InternalReference, \
    DatabaseReference
from .ReferenceException import ReferenceTypeUnknownException


class BaseReferenceParser:
    """
    The base class for parsers of BaseReference.
    """
    def parse(self, ID: str) -> BaseReference:
        """
        Construct a BaseReference object from a simplified identity string.

        Parameters
        ----------
        ID : str
            A string representing the simplified identity of a reference.
        
        Raises
        ------
        ReferenceNotFoundException
            Raised when the given identity does not match any reference.
        ReferenceTypeUnknownException
            Raised when the given identity can not be understood 
            (i.e. of invalid format).

        Returns
        -------
        BaseReference
            The parsed reference.
        """
        raise NotImplementedError(BaseReferenceParser.parse)

class StringReferenceParser(BaseReferenceParser):
    """
    The class that resolve references with string identity.
    """
    def __init__(self, namespace: str = '', referenceType: str = ''):
        """
        Initialize a StringReferenceParser.
        
        Parameters
        ----------
        namespace : str, optional
            The namespace of all resolved references.
            The default is an empty string, i.e. the referred object is in 
            the same namespace as the referring object.
        referenceType : str, optional
            The type of all resolved references.
            The default is an empty string, i.e. the reference type is unknown.
        
        Returns
        -------
        None.
        """
        self.namespace = namespace
        self.referenceType = referenceType
    
    def parse(self, ID: str) -> BaseReference:
        """
        Overrides BaseReferenceParser.parse().
        """
        if len(ID) == 0:
            raise ReferenceTypeUnknownException(ID)
        
        return BaseReference(ID, self.namespace, self.referenceType)

class DoiReferenceParser(StringReferenceParser):
    """
    The class that resolve references as Digital Object Identifier (DOI).
    """
    def __init__(self):
        """
        Initialize a DoiReferenceParser.
        
        Returns
        -------
        None.
        """
        super().__init__(referenceType = 'DOI')
    
    @staticmethod
    def parse(ID: str) -> DOIReferenece:
        """
        Overrides StringReferenceParser.parse().
        """
        if not ID.startswith('10.') or '/' not in ID:
            raise ReferenceTypeUnknownException(ID)
        
        separatorIndex = ID.index('/')
        if separatorIndex + 1 == len(ID):
            raise ReferenceTypeUnknownException(ID)
        
        return DOIReferenece(ID[separatorIndex + 1:], ID[:separatorIndex])

class InternalReferenceParser(StringReferenceParser):
    """
    The class that resolve string as internal references.
    """
    availableNamespaces = [
        'calibration', 'context', 'experiment', 'method', 'part'
    ]
    
    def __init__(self):
        """
        Initialize an InternalReferenceParser.
        
        Returns
        -------
        None.
        """
        super().__init__(referenceType = 'internal')
    
    @staticmethod
    def parse(ID: str) -> InternalReference:
        """
        Overrides StringReferenceParser.parse().
        """
        if ':' not in ID:
            raise ReferenceTypeUnknownException(ID)
        
        separatorIndex = ID.index(':')
        namespace = ID[:separatorIndex]
        if separatorIndex >= len(ID) or \
           namespace not in InternalReferenceParser.availableNamespaces:
            raise ReferenceTypeUnknownException(ID)
        
        return InternalReference(ID[:separatorIndex], namespace)

class DatabaseReferenceParser(StringReferenceParser):
    """
    The class that resolve references as entries in external databases.
    """
    def __init__(self, supportedDatabases: list[str] = None):
        """
        Initialize a DatabaseReferenceParser.
        
        Returns
        -------
        None.
        """
        super().__init__(referenceType = 'database')
        self.supportedDatabases = supportedDatabases or list()
    
    def parse(self, ID: str) -> DOIReferenece:
        """
        Overrides StringReferenceParser.parse().
        """
        if ':' not in ID:
            raise ReferenceTypeUnknownException(ID)
        
        fields = ID.split(':')
        database = fields[0].strip()
        if len(fields) < 3 or database not in self.supportedDatabases:
            raise ReferenceTypeUnknownException(ID)
        
        return DatabaseReference(''.join(fields[2:]), 
                                 namespace = fields[1].strip(), 
                                 database = fields[0].strip())

class LinkReferenceParser(StringReferenceParser):
    """
    The class that resolve references as web links (common URLs).
    """
    supportedPrefixes = ['http://', 'https://', 'ftp://']
    
    def __init__(self):
        """
        Initialize a LinkReferenceParser.
        
        Returns
        -------
        None.
        """
        super().__init__(referenceType = 'link')
    
    @staticmethod
    def parse(ID: str) -> LinkReference:
        """
        Overrides StringReferenceParser.parse().
        """
        prefix = next(iter(X for X in LinkReferenceParser.supportedPrefixes 
                           if ID.startswith(X)), None)
        if prefix is None:
            raise ReferenceTypeUnknownException(ID)
        
        path = ID[len(prefix):]
        if '/' in path:
            delimiterIndex = path.rindex('/')
        elif '\\' in path:
            delimiterIndex = path.rindex('\\')
        elif ':' in path:
            delimiterIndex = path.rindex('\\')
        else:
            return LinkReference(path, prefix)
        return LinkReference(path[delimiterIndex + 1:], 
                             namespace = prefix + path[:delimiterIndex + 1])
