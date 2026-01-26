#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:26:31 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Registration import BaseRegistration
from .Result import BaseRegistrationResult


class FileRegistration(BaseRegistration):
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
    
    def registerFiles(self, formatName: str, filenames: list[str], 
                      metadata: dict[int, object]) -> BaseRegistrationResult:
        """
        Register multiple files.

        Parameters
        ----------
        formatName : str
            A string indicating the file format.
        filenames : str[str]
            A list of paths pointing to the files to register.
        metadata : dict[str, object]
            A dictionary of key-value pairs representing IDs and values of 
            the required meta-information about the file.

        Returns
        -------
        BaseRegistrationResult
            The result of registration.
        """
        raise NotImplementedError(self.registerFiles)
