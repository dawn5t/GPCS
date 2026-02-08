#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Feb  7 12:02:42 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
import os.path
from .FileTemplate import FileTemplate, TemplateFile


class FileTemplateFactory:
    """
    The base class of factories for FileTemplate.
    """
    @staticmethod
    def createFromFile(fileInfoFilename: str, 
                       fileDirectory: str) -> FileTemplate:
        """
        Create a FileTemplate object from data files.

        Parameters
        ----------
        fileInfoFilename : str
            A string representing the path to a JSON file containing 
            the information about associated files of the template.
        fileDirectory : str
            A string representing the path to a directory containing 
            the associated template files.

        Returns
        -------
        FileTemplate
            A new FileTemplate object.
        """
        with open(fileInfoFilename, 'r') as fileInfoFile:
            fileInfoList = json.loads(fileInfoFile.read())
            files = [TemplateFile(X['name'], X['suffix'], X['size'], 
                                  X['description'], 
                                  os.path.join(fileDirectory, 
                                               X['name'] + X['suffix'])) 
                     for X in fileInfoList]
        return FileTemplate(0, '', '', files)
    
    @staticmethod
    def dumpToDataFile(template: FileTemplate, fileInfoFilename: str, 
                       fileDirectory: str):
        """
        Write a template to data files.

        Parameters
        ----------
        template : FileTemplate
            The FileTemplate to write to file.
        fileInfoFilename : str
            Path to write the information about the associated files.
        fileDirectory : str
            A string representing the path to a directory to store 
            the associated template files.

        Returns
        -------
        None
        """
        # Copy the template files to the same parent directory
        for file in template.files:
            sourceFilename = os.path.abspath(file.staticPath)
            targetFilename = \
                os.path.abspath(os.path.join(fileDirectory, 
                                             file.name + file.suffix))
            if os.path.exists(sourceFilename) and \
               sourceFilename != targetFilename:
                with open(sourceFilename, 'rb') as sourceFile:
                    with open(targetFilename, 'wb') as targetFile:
                        targetFile.write(sourceFile.read())
        
        with open(fileInfoFilename, 'w') as fileInfoFile:
            json.dumps(fileInfoFile, 
                       [{'name': X.name, 'suffix': X.suffix, 'size': X.size, 
                         'description': X.description} 
                        for X in template.files])
