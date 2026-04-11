#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Feb  7 12:02:42 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
import os.path
from infrastructure.config.Localization import BaseLocalizationConfig
from infrastructure.localization.Lookup import LookupTranslation
from .FileTemplate import FileTemplate, TemplateFile


class FileTemplateFactory:
    """
    The base class of factories for FileTemplate.
    """
    @staticmethod
    def createFromFile(fileInfoFilename: str, filesDirectory: str, 
                       localeFilename: str = '', 
                       localizationConfig: BaseLocalizationConfig = None) \
                      -> FileTemplate:
        """
        Create a FileTemplate object from data files.

        Parameters
        ----------
        fileInfoFilename : str
            A string representing the path to a JSON file containing 
            the information about associated files of the template.
        filesDirectory : str
            A string representing the path to a directory containing 
            the associated template files.
        localeFilename : str, optional
            A string representing the path to a JSON file containing 
            the translations about the template.
            The default is an empty string, i.e. no translation.
        localizationConfig : BaseLocalizationConfig or NoneType, optional
            A BaseLocalizationConfig object holding the configuration for 
            translating messages, or None if no translation.
            The default is None.

        Returns
        -------
        FileTemplate
            A new FileTemplate object.
        """
        if os.path.exists(localeFilename) and localizationConfig is not None:
            with open(localeFilename, 'r') as localeFile:
                localeMap = json.loads(localeFile.read())
                translation = LookupTranslation(localeMap, localizationConfig)
        else:
            translation = None
        
        with open(fileInfoFilename, 'r') as fileInfoFile:
            fileInfoList = json.loads(fileInfoFile.read())
            files = [TemplateFile(X['name'], X['suffix'], X['size'], 
                                  X['description'], 
                                  os.path.join(filesDirectory, 
                                               X['name'] + X['suffix']), 
                                  translation) 
                     for X in fileInfoList]
        return FileTemplate(0, '', '', files)
    
    @staticmethod
    def dumpToDataFile(template: FileTemplate, fileInfoFilename: str, 
                       filesDirectory: str, localeFilename: str = ''):
        """
        Write a template to data files.

        Parameters
        ----------
        template : FileTemplate
            The FileTemplate to write to file.
        fileInfoFilename : str
            Path to write the information about the associated files.
        filesDirectory : str
            A string representing the path to a directory to store 
            the associated template files.
        localeFilename : str, optional
            Path to write the translations.
            The default is an empty string, i.e. no translation.

        Returns
        -------
        None
        """
        # Copy the template files to the same parent directory
        for file in template.files:
            sourceFilename = os.path.abspath(file.staticPath)
            targetFilename = \
                os.path.abspath(os.path.join(filesDirectory, 
                                             file.name + file.suffix))
            if os.path.exists(sourceFilename) and \
               sourceFilename != targetFilename:
                with open(sourceFilename, 'rb') as sourceFile:
                    with open(targetFilename, 'wb') as targetFile:
                        targetFile.write(sourceFile.read())
        
        with open(fileInfoFilename, 'w') as fileInfoFile:
            fileInfoFile.write(
                json.dumps([{'name': X.name, 'suffix': X.suffix,
                             'size': X.size, 'description': X.description} 
                            for X in template.files]))
        
        if len(localeFilename) > 0:
            localeMap = dict()
            for file in template.files:
                localeMap.update(file.translation.localeMap)
            with open(localeFilename, 'w') as localeFile:
                localeFile.write(json.dumps(localeMap))
