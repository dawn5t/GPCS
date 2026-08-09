#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jan 11 11:10:09 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Operation import BaseOperatingStep, BaseOperation


class BaseOperationFactory:
    """
    The base class of factories for BaseOperation.
    """
    @staticmethod
    def createFromFile(dataFilename: str) -> BaseOperation:
        """
        Create a BaseOperation object from a data file.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a markdown file containing 
            the description of the operation.

        Returns
        -------
        BaseOperation
            A new BaseOperation object.
        """
        with open(dataFilename, 'r') as dataFile:
            while True:
                line = dataFile.readline()
                if len(line) == 0:
                    return BaseOperation([])
                if line.strip() == '## Steps':
                    break
            
            steps = []
            while True:
                line = dataFile.readline()
                if len(line) == 0:
                    break
                fields = line.split('.')
                if fields[0].isdigit():
                    name = \
                        BaseOperationFactory.unserializeText(fields[1]).strip()
                    description = ''
                    while True:
                        line = dataFile.readline()
                        if len(line.strip()) == 0:
                            break
                        description += line
                    description = \
                        BaseOperationFactory.unserializeText(description)
                    steps.append(BaseOperatingStep(name, description))
            
            return BaseOperation(steps)
    
    @staticmethod
    def dumpToDataFile(operation: BaseOperation, dataFilename: str):
        """
        Write genes to a data file (markdown).

        Parameters
        ----------
        operation : BaseOperation
            A operation to write to file.
        dataFilename : str
            Path to write the operation.

        Returns
        -------
        None
        """
        dataFile = open(dataFilename, 'w')
        dataFile.write('## Steps\n')
        dataFile.write('\n'.join('{}. {}\n{}\n'.
                                 format(i + 1, 
                                        BaseOperationFactory.
                                        serializeText(X.name), 
                                        BaseOperationFactory.
                                        serializeText(X.description)) 
                                 for i, X in enumerate(operation.steps)))
        dataFile.close()
    
    @staticmethod
    def serializeText(text: str) -> str:
        """
        Serialize a text string into a string.

        Parameters
        ----------
        text : str
            A string to serialize.

        Returns
        -------
        str
            A serialized string.
        """
        return text.replace('\n', '\\n')
    
    @staticmethod
    def unserializeText(value: str) -> str:
        """
        Unserialize a string into a text string.

        Parameters
        ----------
        value : str
            A string to unserialize.

        Returns
        -------
        str
            An unserialized string.
        """
        return value.replace('\\n', '\n')
