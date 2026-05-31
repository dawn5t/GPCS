#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Oct 18 18:19:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Reference import BaseReferenceConfig
from .Reference import \
    BaseReference, LinkReference, DOIReferenece, \
    InternalReference, DatabaseReference
from .ReferenceException import ReferenceTypeUnknownException
from .ReferenceParser import \
    DoiReferenceParser, InternalReferenceParser, DatabaseReferenceParser, \
    LinkReferenceParser


class BaseReferenceFactory:
    """
    The factory class for BaseReference.
    """
    @staticmethod
    def availableType() -> list[str]:
        """
        Get the supported types of reference.

        Returns
        -------
        list[str]
            A list of string representing the supported reference types.
        """
        return ('', 'link', 'DOI', 'internal', 'database')
        
    @staticmethod
    def createFromDict(classData: dict) -> BaseReference:
        """
        Create a BaseReference object from a dictionary.

        Parameters
        ----------
        classData : dict
            A dictionary containing the information about a reference.

        Returns
        -------
        BaseReference
            A new BaseReference object.
        """
        if 'referenceType' in classData:
            if classData['referenceType'] == 'link':
                return LinkReference.fromDict(classData)
            if classData['referenceType'] == 'DOI':
                return DOIReferenece.fromDict(classData)
            if classData['referenceType'] == 'internal':
                return InternalReference.fromDict(classData)
            if classData['referenceType'] == 'database':
                return DatabaseReference.fromDict(classData)
        return BaseReference.fromDict(classData)
    
    @staticmethod
    def createFromNamespaceAndID(referenceType: str, namespace: str, 
                                 ID: str, database: str = '', 
                                 config: BaseReferenceConfig = None, ) \
                                -> BaseReference:
        """
        Create a BaseReference object from a namespace and an identity in 
        the namepsace.

        Parameters
        ----------
        referenceType : str
            A string indicating the type of the reference.
        namespace : str
            A string representing the namespace to which the reference belongs.
        ID : str
            A string representing the identity of the reference in 
            the namespace.
        database : str, optional
            A string representing the name of the database providing 
            the reference, when **referenceType** is 'database'.
            The default is an empty string, i.e. no database.
        config : BaseReferenceConfig or NoneType, optional
            A BaseReferenceConfig object holding the configuration for 
            parsing and resolving references, or None if no configuration 
            shall be used.
            The default is None.

        Returns
        -------
        BaseReference
            A new BaseReference object.
        """
        if referenceType == 'DOI':
            return DOIReferenece(ID, namespace)
        if referenceType == 'link':
            return LinkReference(ID, namespace)
        if referenceType == 'internal':
            return InternalReference(ID, namespace)
        if referenceType == 'database':
            return DatabaseReference(ID, namespace, database = database)
        return BaseReference(ID, namespace, referenceType)
    
    @staticmethod
    def createFromString(ID: str, config: BaseReferenceConfig = None) \
                        -> BaseReference:
        """
        Create a BaseReference object from a string.

        Parameters
        ----------
        ID : str
            A string representing the identity of a reference.
        config : BaseReferenceConfig or NoneType, optional
            A BaseReferenceConfig object holding the configuration for 
            parsing and resolving references, or None if no configuration 
            shall be used.
            The default is None.

        Returns
        -------
        BaseReference
            A new BaseReference object.
        """
        try:
            return DoiReferenceParser.parse(ID)
        except ReferenceTypeUnknownException:
            pass
        
        try:
            return InternalReferenceParser.parse(ID)
        except ReferenceTypeUnknownException:
            pass
        
        try:
            return LinkReferenceParser.parse(ID)
        except ReferenceTypeUnknownException:
            pass
        
        if config is not None:
            parser = DatabaseReferenceParser(config.baseUrlMap.keys())
            try:
                return parser.parse(ID)
            except ReferenceTypeUnknownException:
                raise
