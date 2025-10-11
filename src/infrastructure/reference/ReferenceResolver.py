#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Oct 10 16:43:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Reference import BaseReference
from .ReferenceException import ReferenceTypeUnknownException


class BaseReferenceResolver:
    """
    The base class for resolvers of BaseReference.
    """
    def __init__(self):
        """
        Initialize a BaseReferenceResolver object.

        Returns
        -------
        None.
        """
        self.resolverType = ''
    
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
        raise NotImplementedError(BaseReferenceResolver.parse)

class StringReferenceResolver(BaseReferenceResolver):
    """
    The class that resolve references with integer identity.
    """
    def __init__(self, namespace: str = '', referenceType: str = ''):
        """
        Initialize an IntegerReferenceResolver.

        Returns
        -------
        None.
        """
        self.resolverType = 'string'
        self.namespace = namespace
        self.referenceType = referenceType
    
    def parse(self, ID: str) -> BaseReference:
        """
        Overrides BaseReferenceResolver.parse().
        """
        if len(ID) == 0:
            raise ReferenceTypeUnknownException(ID)
        
        return BaseReference(ID, self.namespace, self.referenceType)
