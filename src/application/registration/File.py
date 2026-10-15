#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:26:31 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from application.maintenance.RelationshipBatch import batchedRelationships
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import TemplateDB
from model.template.FileTemplate import FileTemplate
from model.template.TemplateRepository import FileTemplateRepository
from .Registration import BaseRegistration
from .Result import SingleRegistrationResult, MultipleRegistrationResult


class TemplateFile:
    """
    The container class for information about a file in a template for 
    file registration.
    """
    def __init__(self, name: str, suffix: str = '', size: int = 0, 
                 description: str = '', staticPath: str = ''):
        """
        Initialize a TemplateFile object.

        Parameters
        ----------
        name : str
            A string representing the name of the file (suffix not included).
        suffix : str, optional
            A string representing the suffix of the file.
            The default is an empty string, i.e. no suffix.
        size : int, optional
            An integer indicating the size of the file in bytes.
            The default is 0.
        description : str, optional
            A string representing the description of the file.
            The default is an empty string.
        staticPath : str, optional
            A string representing the path to the file.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.name = name
        self.suffix = suffix
        self.size = size
        self.description = description
        self.staticPath = staticPath

class FileRegistrationTemplate:
    """
    The container class for information about a template for file registration.
    """
    def __init__(self, name: str, files: list[TemplateFile], 
                 multipleFiles: bool = False):
        """
        Initialize a FileRegistrationTemplate object.

        Parameters
        ----------
        name : str
            A string representing the name of the template.
        files : list[TemplateFile]
            A list of TemplateFile objects holding the information about 
            a combination of files associated with the template.
        multipleFiles : bool, optional
            Whether multiple files of a same type (as indicated in **files**) 
            can be registered at a same time.
            The default is False.

        Returns
        -------
        None.
        """
        self.name = name
        self.files = files
        self.multipleFiles = multipleFiles

class FileRegistration(BaseRegistration):
    """
    The mixin service class for registering new files
    """
    def __init__(self, config: BaseServiceConfig = None, 
                 templateType: str = ''):
        """
        Initialize a ContextFileRegistration object.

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
            FileTemplateRepository(TemplateDB(config.staticResource), 
                                   config.localizationOption)
        templates = self.templateRepository.getByType(self.templateType)
        self.templateMap: dict[str, list[FileTemplate]] = \
            {X: [Y for Y in templates if Y.subtype == X] 
             for X in set(X.subtype for X in templates)}
    
    def fileTemplates(self, formatName: str) -> list[FileRegistrationTemplate]:
        """
        Return the template files for the specified format.

        Parameters
        ----------
        formatName : str
            The format name of the file (or a group of files) to upload.

        Returns
        -------
        list[FileRegistrationTemplate]
            A list of FileRegistrationTemplate objects holding the information 
            about the template of the specified format.
        """
        templates = self.templateMap.get(formatName, [])
        if len(templates) == 0:
            return []
        return [FileRegistrationTemplate(X.name, 
                                         [TemplateFile(
                                             Y.name, Y.suffix, Y.size, 
                                             Y.localizedDescription(), 
                                             Y.staticPath) for Y in X.files], 
                                         X.multipleFiles) 
                for X in templates]
    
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
        templates = self.templateMap.get(formatName, [])
        if len(templates) == 0:
            return SingleRegistrationResult(0, 
                                            'file format {} is not supported'.
                                            format(formatName))
        template = templates[0]
        if len(template.files) != 1:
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

    @batchedRelationships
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
        result = MultipleRegistrationResult([])
        
        templates = self.templateMap.get(formatName, [])
        if len(templates) == 0:
            result.message = \
                'file format {} is not supported'.format(formatName)
            return result
        template = templates[0]
        if len(template.files) != 1:
            result.message = \
                'multiple files not supported for the file format "{}"'.\
                format(formatName)
            return result
        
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
