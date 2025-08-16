#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:26:31 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Result import BaseRegistrationResult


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

class FileRegistration:
    """
    The mixin service class for registering new files
    """
    def availableFormat(self) -> list:
        """
        Get acceptable format of input file(s)

        Returns
        -------
        list
            A list of string indicating the acceptable option that can be 
            passed to the 'formatName' argument when calling other methods.
        """
        raise NotImplementedError(self.availableFormat)
    
    def defaultSuffixes(self, formatName: str) -> list:
        """
        Return the default filename suffixes for the specified format.

        Parameters
        ----------
        formatName : str
            The format name of the file (or a group of files) to upload.

        Returns
        -------
        list
            A list of string indicating the default suffix for each file 
            in the specified format.
        """
        raise NotImplementedError(self.defaultSuffix)
    
    def metadata(self, formatName: str) -> list:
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
    
    def registerFiles(self, formatName: str, filenames: list[str], 
                      metadata: dict[str, object]) -> BaseRegistrationResult:
        """
        Register multiple files.

        Parameters
        ----------
        formatName : str
            A string indicating the file format.
        filenames : str[str]
            A list of paths pointing to the files to register.
        metadata : dict[str, object]
            A dict of key-value pairs representing IDs and values of 
            the required meta-information about the file.

        Returns
        -------
        BaseRegistrationResult
            The result of registration.
        """
        raise NotImplementedError(self.registerFiles)
