#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:26:31 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Registration import BaseRegistration
from .Result import SingleRegistrationResult, MultipleRegistrationResult


class FileRegistration(BaseRegistration):
    """
    The mixin service class for registering new files
    """
    repeatedFileSuffix = '...'
    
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
    
    def registerFile(self, formatName: str, filename: str, 
                     metadata: dict[int, object]) -> SingleRegistrationResult:
        """
        Register a single file.

        Parameters
        ----------
        formatName : str
            A string indicating the format of the combination.
        filename : st
            A path pointing to the file to register.
        metadata : dict[str, object]
            A dictionary of key-value pairs representing IDs and values of 
            the required meta-information about the file. The length of 
            **metadata** equals to the number of metadata entries for 
            the file combination.

        Returns
        -------
        SingleRegistrationResult
            The result of registration.
        """
        if len(X for X in self.defaultSuffixes(formatName) 
               if X != self.repeatedFileSuffix) != 1:
            return SingleRegistrationResult(0, 
                                            'single file not supported for '
                                            'the file format "{}"'.
                                            format(formatName))
        return self.registerFileCombination(formatName, [filename], metadata)

    def registerFileCombination(self, formatName: str, filenames: list[str], 
                                metadata: dict[int, object]) \
                               -> SingleRegistrationResult:
        """
        Register a combination of files (potentially of different file format).

        Parameters
        ----------
        formatName : str
            A string indicating the format of the combination.
        filenames : str[str]
            A list of paths pointing to the files to register.
        metadata : dict[str, object]
            A dictionary of key-value pairs representing IDs and values of 
            the required meta-information about the file. The length of 
            **metadata** equals to the number of metadata entries for 
            the file combination.

        Returns
        -------
        SingleRegistrationResult
            The result of registration.
        """
        raise NotImplementedError(self.registerFileCombination)

    def registerFiles(self, formatName: str, filenames: list[str], 
                      metadataList: list[dict[int, object]]) \
                     -> MultipleRegistrationResult:
        """
        Register multiple files of a same format.

        Parameters
        ----------
        formatName : str
            A string indicating the file format.
        filenames : str[str]
            A list of paths pointing to the files to register.
        metadataList : list[dict[str, object]]
            A list of dictionaries of key-value pairs representing IDs and 
            values of the required meta-information about each file. 
            The length of the list equals to the length of **filenames**, 
            and the length of each dictionary equals to the number of metadata 
            entries for each file.

        Returns
        -------
        MultipleRegistrationResult
            The result of registration.
        """
        if len(X for X in self.defaultSuffixes(formatName) 
               if X != self.repeatedFileSuffix) != 1:
            return MultipleRegistrationResult([], 
                                              message = 
                                              'multiple files not supported '
                                              'for the file format "{}"'.
                                              format(formatName))
        
        result = MultipleRegistrationResult([])
        
        IDs = []
        for filename, metadata in zip(filenames, metadataList):
            partialResult = self.registerFile(formatName, filename, metadata)
            if partialResult.successful:
                IDs.append(partialResult.ID)
            else:
                return result
        
        result.IDs = IDs
        result.setSuccessful()
        return result
