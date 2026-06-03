#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  2 19:07:24 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from infrastructure.versioning.Datetime import Date
from .Result import BaseCommandResult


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

class Reference:
    """
    The container class holding the reference to an object.
    """
    def __init__(self, referenceType: str, ID: str, namespace: str = '', 
                 database: str = '', link: str = ''):
        """
        Initialize a Reference object.

        Parameters
        ----------
        referenceType : str
            A string of either 'link', 'DOI' or 'database' indicating the type 
            of the reference.
        ID : str
            The identity of the referred object within a namespace.
        namespace : str, optional
            The parent namespace of the referred object.
            The default is an empty string, i.e. the referred object is in 
            the same namespace as the referring object.
        database : str, optional
            The name of the database providing the reference, when 
            **referenceType** is 'database'.
            The default is an empty string, i.e. no database.
        link : str, optional
            The link (URL) associated with the reference. 
            The default is an empty string, i.e. no link.

        Returns
        -------
        None.
        """
        self.referenceType = referenceType
        self.ID = ID
        self.namespace = namespace
        self.database = database
        self.link = link

class BaseCommand:
    """
    The base class for command (modification) services.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a BaseCommand object.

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
    
    def metadata(self, ID: int = None) -> list[MetadataEntry]:
        """
        Get information about the metadata required for updating an item.

        Parameters
        ----------
        ID : int or NoneType, optional
            An integer representing the identity of the item whose metadata 
            shall be returned, or None if general metadata shall be returned.

        Returns
        -------
        list
            A list of MetadataEntry objects containing the information 
            about the metadata to supply when calling **update()**.
        """
        return self.metadataSpecification()
    
    def metadataSpecification(self) -> list[MetadataEntry]:
        """
        Get the specification about the metadata required for updating an item.
        
        Returns
        -------
        list[MetadataEntry]
            A list of MetadataEntry objects containing the specification  
            about the metadata to supply when updating items.
        """
        raise NotImplementedError(BaseCommand.metadataSpecification)
    
    def validMetadata(self, metadata: dict[int, object]) -> bool:
        """
        Validate a specific set of metadata.

        Parameters
        ----------
        metadata : dict[int, object]
            A dictionary of key-value pairs representing IDs and values of 
            the a set of meta-information to check.

        Returns
        -------
        bool
            Whether the given set of metadata is valid.
        """
        metadataEntries = self.metadata()
        return all((ID == X.ID for X in metadataEntries) 
                   for ID in metadata.keys())
    
    def update(self, ID: int, metadata: dict[str, object], 
               references: list[Reference] = None) -> BaseCommandResult:
        """
        Update an existing item of specified ID.

        Parameters
        ----------
        ID : int
            The identity of an item to update.
        metadata : dict[str, object]
            A dict of key-value pairs representing IDs and values of 
            the required meta-information about the item.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the item, 
            or None if no associated references.
            The default is None.

        Returns
        -------
        BaseCommandResult
            A BaseCommandResult representing result of the updating.
        """
        raise NotImplementedError(BaseCommand.update)
    
    def remove(self, ID: int) -> bool:
        """
        Remove an item of specified ID.

        Parameters
        ----------
        ID : int
            The identity of an item to remove.

        Returns
        -------
        bool
            Whether the removal succeded.
        """
        raise NotImplementedError(BaseCommand.remove)
    
    def _parseMetadata(self, metadata: dict[int, object]) -> dict[str, object]:
        """
        Parse a specific set of metadata.

        Parameters
        ----------
        metadata : dict[str, object]
            A dictionary of key-value pairs representing IDs and values of 
            the a set of meta-information to parse.

        Returns
        -------
        dict[str, object]
            A dictionary of key-value pairs representing argument names and 
            values of the parsed meta-information.
        """
        matchedMetadata = {}
        for ID, value in metadata.items():
            for entry in self.metadata():
                if entry.ID == ID:
                    matchedMetadata[entry.argumentName] = value
                    break
        return matchedMetadata
    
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
    
    def _parseReferences(self, references: list[Reference]) -> ReferenceList:
        """
        Parse a string as a collection of references.

        Parameters
        ----------
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the unit, 
            or None if no associated references.
            The default is None.

        Returns
        -------
        ReferenceList
            A ReferenceList object containing the parsed references.
        """
        factory = BaseReferenceFactory
        return ReferenceList([factory.createFromNamespaceAndID(
                                  X.referenceType, X.namespace, X.ID, 
                                  X.database, self.config.referenceOption) 
                              for X in references 
                              if X.referenceType in factory.availableType()])
