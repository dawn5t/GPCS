#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jan 11 11:10:09 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import re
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

        Raises
        ------
        ValueError
            The steps header declares an unsupported escape format version.
        """
        with open(dataFilename, 'r', encoding='utf-8') as dataFile:
            while True:
                line = dataFile.readline()
                if len(line) == 0:
                    return BaseOperation([])
                if line.strip() == '## Steps':
                    break
            
            steps = []
            escaped = False
            while True:
                line = dataFile.readline()
                if len(line) == 0:
                    break
                version = re.fullmatch(r'<!-- GPCS operation escapes (\S+) -->',
                                       line.strip()) if not steps else None
                if version is not None:
                    if version[1] != 'v2':
                        raise ValueError('Unsupported operation escape version: ' + version[1])
                    escaped = True
                    continue
                fields = line.split('.', 1)
                if fields[0].isdigit():
                    name = \
                        BaseOperationFactory.unserializeText(fields[1], escaped).strip()
                    description = ''
                    while True:
                        line = dataFile.readline()
                        if len(line.strip()) == 0:
                            break
                        description += line
                    if escaped and description.endswith('\n'):
                        description = description[:-1]
                    description = \
                        BaseOperationFactory.unserializeText(description, escaped)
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
        dataFile = open(dataFilename, 'w', encoding='utf-8')
        dataFile.write('## Steps\n<!-- GPCS operation escapes v2 -->\n')
        dataFile.write('\n'.join('{}. {}\n{}\n'.
                                 format(i + 1, 
                                        BaseOperationFactory.
                                        serializeText(X.name, True), 
                                        BaseOperationFactory.
                                        serializeText(X.description, True)) 
                                 for i, X in enumerate(operation.steps)))
        dataFile.close()
    
    @staticmethod
    def serializeText(text: str, escaped: bool = False) -> str:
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
        if escaped:
            text = text.replace('\\', '\\\\')
        return text.replace('\n', '\\n')
    
    @staticmethod
    def unserializeText(value: str, escaped: bool = False) -> str:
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
        if escaped:
            return re.sub(r'\\([\\n])', lambda match: '\n' if match[1] == 'n' else '\\', value)
        return value.replace('\\n', '\n')
