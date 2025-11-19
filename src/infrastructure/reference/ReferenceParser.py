#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Nov 19 18:37:02 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Reference import BaseReference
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
