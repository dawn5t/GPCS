#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 17:17:20 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import TemplateDB
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from infrastructure.versioning.Datetime import Date
from model.template.Template import BaseTemplate
from model.template.TemplateRepository import BaseTemplateRepository


class MetadataEntry:
    """
    The base container class for metadata entry of files
    """
    def __init__(self, ID: int, argumentName: str, genericName: str, 
                 valueType: type, mandatory = False, defaultValue = None):
        """
        Initialize a MetadataEntry object.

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
    def __init__(self, config: BaseServiceConfig = None, 
                 templateType: str = ''):
        """
        Initialize a BaseRegistration object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.
        templateType : str, optional
            A string representing the type of the file template for 
            registration.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.config = config or BaseServiceConfig()
        self.templateType = templateType
        self.templateRepository = \
            BaseTemplateRepository(TemplateDB(config.staticResource))
        templates = self.templateRepository.getByType(self.templateType)
        self.templateMap: dict[str, list[BaseTemplate]] = \
            {X: [Y for Y in templates if Y.subtype == X] 
             for X in set(X.subtype for X in templates)}
    
    def availableFormat(self) -> list[str]:
        """
        Get acceptable format of input for registration.

        Returns
        -------
        list[str]
            A list of string indicating the acceptable option that can be 
            passed to the 'formatName' argument when calling other methods.
        """
        return list(self.templateMap.keys())
    
    def metadata(self, formatName: str) -> list[MetadataEntry]:
        """
        Get information about the metadata required for registering a file.

        Parameters
        ----------
        formatName : str
            A string indicating the format to register.

        Returns
        -------
        list
            A list of MetadataEntry objects containing the information 
            about the metadata to supply when calling **register()**.
        """
        templates = self.templateMap.get(formatName, [])
        if len(templates) == 0:
            return []
        
        template = templates[0]
        metadataList = self.metadataSpecification(formatName)
        for metadata in metadataList:
            matchedMetadata = next(iter(X for X in template.metadata 
                                        if X.name == metadata.argumentName), 
                                   None)
            if matchedMetadata is not None:
                metadata.defaultValue = matchedMetadata.defaultValue
        return metadataList
    
    def metadataSpecification(self, formatName: str) -> list[MetadataEntry]:
        """
        Get the specification about the metadata required for registering 
        a file.
        
        Parameters
        ----------
        formatName : str
            A string indicating the format to register.
        
        Returns
        -------
        list[MetadataEntry]
            A list of MetadataEntry objects containing the specification  
            about the metadata to supply when registrating items.
        """
        raise NotImplementedError(BaseRegistration.metadataSpecification)
    
    def parseMetadata(self, metadata: dict[int, object], formatName: str, 
                      fillMissingEntry: bool = True) -> dict[str, object]:
        """
        Parse a specific set of metadata.

        Parameters
        ----------
        metadata : dict[str, object]
            A dictionary of key-value pairs representing IDs and values of 
            the a set of meta-information to parse.
        formatName : str
            A string indicating the file format associated with the metadata.
        fillMissingEntry : bool, optional
            Whether missing non-mandatory metadata entries shall be added with 
            their default values.
            The default is True.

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
        
        if fillMissingEntry:
            specification = self.metadataSpecification(formatName)
            for entry in specification:
                if entry.argumentName not in matchedMetadata and \
                   not entry.mandatory:
                    matchedMetadata[entry.argumentName] = entry.defaultValue
        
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
    
    def _parseDate(self, dateString: str) -> Date:
        """
        Parse a date string into a date.

        Parameters
        ----------
        dateString : str
            A string representing a date.

        Returns
        -------
        Date
            A Date object representing the parsed date.
        """
        return Date.fromString(dateString)
    
    def parseReferences(self, referenceString: str) -> ReferenceList:
        """
        Parse a string as a collection of references.

        Parameters
        ----------
        referenceString : str
            A string representing the identity of a series of references.

        Returns
        -------
        ReferenceList
            A ReferenceList object containing the parsed references.
        """
        if len(referenceString) == 0:
            return ReferenceList()
        return ReferenceList([BaseReferenceFactory.
                              createFromString(referenceString, 
                                               self.config.referenceOption)])
