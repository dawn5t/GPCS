#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 17:17:20 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory


class BaseMetadataEntry:
    """
    The base container class for metadata entry of files
    """
    def __init__(self, ID: int, argumentName: str, genericName: str, 
                 valueType: type, mandatory = False, defaultValue = None):
        """
        Initialize a BaseMetadataEntry object.

        Parameters
        ----------
        ID : int
            The ID of the entry in the metadata.
        argumentName : str
            The argument name of the entry, used for function calls.
        genericName : str
            The general name of the entry displayed to users.
        valueType : type
            The type of the entry value.
        mandatory : str, optional
            Whether the entry is mandatory. The default is False.
        defaultValue : object or NoneType, optional
            The default value of the entry if not mandatory. 
            The default is None.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.argumentName = argumentName
        self.genericName = genericName
        self.valueType = valueType
        self.mandatory = mandatory
        self.defaultValue = defaultValue

class BaseRegistration:
    """
    The base class for registration services.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a BaseRegistration object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        self.config = config or BaseServiceConfig()
    
    def metadata(self, formatName: str) -> list[BaseMetadataEntry]:
        """
        Get information about the metadata required for registering a file.

        Parameters
        ----------
        formatName : str
            A string indicating the format to register.

        Returns
        -------
        list
            A list of BaseMetadataEntry objects containing the information 
            about the metadata to supply when calling **register()**.
        """
        raise NotImplementedError(self.metadata)
    
    def parseMetadata(self, metadata: dict[int, object], 
                      formatName: str) -> dict[str, object]:
        """
        Parse a specific set of metadata.

        Parameters
        ----------
        metadata : dict[str, object]
            A dictionary of key-value pairs representing IDs and values of 
            the a set of meta-information to parse.
        formatName : str
            A string indicating the file format associated with the metadata.

        Returns
        -------
        dict[str, object]
            A dictionary of key-value pairs representing argument names and 
            values of the parsed meta-information.
        """
        matchedMetadata = {}
        for ID, value in metadata.items():
            for entry in self.metadata(formatName):
                if entry.ID == ID:
                    matchedMetadata[entry.argumentName] = value
                    break
        return matchedMetadata
        
    def validMetadata(self, metadata: dict[int, object], 
                      formatName: str) -> bool:
        """
        Validate a specific set of metadata.

        Parameters
        ----------
        metadata : dict[int, object]
            A dictionary of key-value pairs representing IDs and values of 
            the a set of meta-information to check.
        formatName : str
            A string indicating the file format associated with the metadata.

        Returns
        -------
        bool
            Whether the given set of metadata is valid.
        """
        metadataEntries = self.metadata(formatName)
        return all((ID == X.ID for X in metadataEntries) 
                   for ID in metadata.keys())
    
    def parseReferences(self, referenceString: str) -> ReferenceList:
        """
        Parse a string as a collection of references.

        Parameters
        ----------
        referenceString : str
            A string representing the identity of a series of references.

        Returns
        -------
        ReferenceList or NoneType
            A ReferenceList object containing the parsed references, or None 
            if the given reference string is invalid.
        """
        if len(referenceString) == 0:
            return None
        return ReferenceList([BaseReferenceFactory.
                              createFromString(referenceString, 
                                               self.config.referenceOption)])
