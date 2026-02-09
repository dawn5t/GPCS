#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Feb  6 20:22:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.config.Localization import BaseLocalizationConfig
from infrastructure.database.StaticResource import TemplateDB
from infrastructure.file.Metafile import BaseMetafile
from .FileTemplate import FileTemplate
from .FileTemplateFactory import FileTemplateFactory
from .Metadata import MetadataList
from .Template import BaseTemplate
from .TemplateException import TemplateNotFoundException


class BaseTemplateRepository:
    """
    The base class of repositories for BaseTemplate.
    """
    metaFilename = 'meta.txt'
    metadataFilename = 'metadata.json'
    filesDirectory = 'files'
    
    def __init__(self, database: TemplateDB):
        """
        Initialize a BaseTemplateRepository object.

        Parameters
        ----------
        database : TemplateDB
            A database of templates.

        Returns
        -------
        None.
        """
        self.database = database
    
    def count(self) -> int:
        """
        Count all file templates in the database
        
        Returns
        -------
        int
            Total number of templates in the database.
        """
        return self.database.count()
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a file template of given identity already exists in 
        the database
        
        Parameters
        ----------
        ID : int
            The identity of the template to search.
        
        Returns
        -------
        bool
            Whether the specified template exists.
        """
        return self.database.exists(ID)
    
    def getByType(self, templateType: str) -> list[BaseTemplate]:
        """
        Get a list of templates by their type.

        Parameters
        ----------
        templateType : str
            A string representing the type of the templates to retrieve.

        Returns
        -------
        list[BaseTemplate]
            A list of BaseTemplate objects representing the templates with 
            the specified type.
        """
        templates = []
        for ID in self.database.idList():
            template = self.retrieveByID(ID)
            if template.templateType == templateType:
                templates.append(template)
        return templates
    
    def getBySubtype(self, templateType: str, subtype: str) \
                    -> list[BaseTemplate]:
        """
        Get a list of templates by their type and subtype.

        Parameters
        ----------
        templateType : str
            A string representing the type of the templates to retrieve.
        subtype : str
            A string representing the subtype of the templates to retrieve.

        Returns
        -------
        list[BaseTemplate]
            A list of BaseTemplate objects representing the templates with 
            the specified type and subtype.
        """
        templates = []
        for ID in self.database.idList():
            template = self.retrieveByID(ID)
            if template.templateType == templateType and \
               template.subtype == subtype:
                templates.append(template)
        return templates
    
    def retrieveByID(self, ID: int) -> BaseTemplate:
        """
        Retrieve a file template with given ID from database

        Parameters
        ----------
        ID : int
            The identity of a template.
        
        Raises
        ------
        TemplateNotFoundException
            Raised when the template of specified ID does not exist.

        Returns
        -------
        BaseTemplate
            A BaseTemplate object containing the information about 
            the specified file template.
        """
        if not self.exists(ID):
            raise TemplateNotFoundException(ID)
        
        # Read the metadata
        dataDir = self.database.dataDirectory(ID)
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'templateType', 'subtype', 
                                        'description'])
        template = BaseTemplate(ID, metaInformation['name'], 
                                metaInformation['templateType'], 
                                metaInformation['subtype'], 
                                metaInformation['description'])
        
        # Read the template metadata
        metadataFilename = os.path.join(dataDir, self.metadataFilename)
        with open(metadataFilename, 'r') as metadataFile:
            template.metadata = MetadataList.fromJSON(metadataFile.read())
        
        return template
    
    def deposit(self, template: BaseTemplate) -> int:
        """
        Deposit a template into the database

        Parameters
        ----------
        template : BaseTemplate
            A file template to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the template.
        """
        ID = template.ID
        if ID is None or ID <= 0:
            # Assign a new ID to the template
            ID = self.database.getAvailableIntID()
            template.ID = ID
        
        dataDir = self.database.dataDirectory(ID)
        if not self.database.exists(ID):
            os.mkdir(dataDir)
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'name': template.name, 
                      'templateType': template.templateType, 
                      'subtype': template.subtype, 
                      'description': template.description})
        
        # Write the file metadata
        metadataFilename = os.path.join(dataDir, self.metadataFilename)
        with open(metadataFilename, 'w') as metadataFile:
            metadataFile.write(template.metadata.toJSON())
        
        return ID
    
    def discard(self, ID: int):
        """
        Remove a BaseTemplate from database.

        Parameters
        ----------
        ID : int
            The identity of a template.
        
        Raises
        ------
        TemplateNotFoundException
            Raised when the template of specified ID does not exist.
        
        Returns
        -------
        None.
        """
        if not self.database.exists(ID):
            raise TemplateNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        for filename in (self.metaFilename, self.metadataFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        os.rmdir(dataDir)

class FileTemplateRepository(BaseTemplateRepository):
    """
    The base class of repositories for FileTemplate.
    """
    fileInfoFilename = 'files.json'
    localeFilename = 'locale.json'
    
    def __init__(self, database: TemplateDB, 
                 localizationConfig: 
                 BaseLocalizationConfig = BaseLocalizationConfig()):
        """
        Initialize a FileTemplateRepository object.

        Parameters
        ----------
        database : TemplateDB
            A database of file templates.
        locale : BaseLocalizationConfig, optional
            A BaseLocalizationConfig object holding the configuration for 
            translating displayed text.
            The default is a BaseLocalizationConfig object initialized with 
            default arguments.

        Returns
        -------
        None.
        """
        super().__init__(database)
        self.localizationConfig = localizationConfig
    
    def getByType(self, templateType: str) -> list[FileTemplate]:
        """
        Overrides BaseTemplateRepository.getByType().
        """
        templates = []
        for ID in self.database.idList():
            dataDir = self.database.dataDirectory(ID)
            fileInfoFilename = os.path.join(dataDir, self.fileInfoFilename)
            if not os.path.exists(fileInfoFilename):
                continue
            template = self.retrieveByID(ID)
            if template.templateType == templateType:
                templates.append(template)
        return templates
    
    def retrieveByID(self, ID: int) -> FileTemplate:
        """
        Retrieve a file template with given ID from database

        Parameters
        ----------
        ID : int
            The identity of a template.
        
        Raises
        ------
        TemplateNotFoundException
            Raised when the template of specified ID does not exist.

        Returns
        -------
        FileTemplate
            A FileTemplate object containing the information about 
            the specified file template.
        """
        if not self.exists(ID):
            raise TemplateNotFoundException(ID)
        
        # Read the metadata
        dataDir = self.database.dataDirectory(ID)
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'templateType', 'subtype', 
                                        'description', 'multipleFiles'])
        
        # Read the template metadata
        metadataFilename = os.path.join(dataDir, self.metadataFilename)
        with open(metadataFilename, 'r') as metadataFile:
            metadata = MetadataList.fromJSON(metadataFile.read())
        
        # Read the associated files
        fileInfoFilename = os.path.join(dataDir, self.fileInfoFilename)
        localeFilename = os.path.join(dataDir, self.localeFilename)
        filesDirectory = os.path.join(dataDir, self.filesDirectory)
        template = FileTemplateFactory.createFromFile(fileInfoFilename, 
                                                      filesDirectory, 
                                                      localeFilename, 
                                                      self.localizationConfig)
        
        template.ID = ID
        template.name = metaInformation['name']
        template.templateType = metaInformation['templateType']
        template.subtype = metaInformation['subtype']
        template.description = metaInformation['description']
        template.multipleFiles = metaInformation['multipleFiles']
        template.metadata = metadata
        
        return template
    
    def deposit(self, template: FileTemplate) -> int:
        """
        Deposit a file template into the database

        Parameters
        ----------
        template : FileTemplate
            A file template to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the template.
        """
        ID = template.ID
        if ID is None or ID <= 0:
            # Assign a new ID to the template
            ID = self.database.getAvailableIntID()
            template.ID = ID
        
        dataDir = self.database.dataDirectory(ID)
        if not self.database.exists(ID):
            os.mkdir(dataDir)
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'name': template.name, 
                      'templateType': template.templateType, 
                      'subtype': template.subtype, 
                      'description': template.description, 
                      'multipleFiles': template.multipleFiles})
        
        # Write the template metadata
        metadataFilename = os.path.join(dataDir, self.metadataFilename)
        with open(metadataFilename, 'w') as metadataFile:
            metadataFile.write(template.metadata.toJSON())
        
        # Write the information about associated files
        fileInfoFilename = os.path.join(dataDir, self.fileInfoFilename)
        localeFilename = os.path.join(dataDir, self.localeFilename)
        filesDirectory = os.path.join(dataDir, self.filesDirectory)
        if not os.path.exists(filesDirectory):
            os.mkdir(filesDirectory)
        FileTemplateFactory.dumpToDataFile(template, fileInfoFilename, 
                                           filesDirectory, localeFilename)
        
        return ID
    
    def discard(self, ID: int):
        """
        Overrides BaseTemplateRepository.discard().
        """
        template = self.retrieveByID(ID)
        for templateFile in template.files:
            if os.path.isfile(templateFile.staticPath):
                os.remove(templateFile.staticPath)
        
        dataDir = self.database.dataDirectory(ID)
        filesDirectory = os.path.join(dataDir, self.filesDirectory)
        if os.path.isdir(filesDirectory):
            os.rmdir(filesDirectory)
        
        for filename in (self.fileInfoFilename, self.localeFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        
        super().discard(ID)
