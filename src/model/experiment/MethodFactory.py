#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jan 11 11:10:09 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Method import BaseMethod, BaseOperation


class BaseMethodFactory:
    """
    The base class of factories for BaseMethod.
    """
    def createFromFile(dataFilename: str) -> BaseMethod:
        """
        Create a BaseMethod object from a data file.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a markdown file containing 
            the description of the method.

        Returns
        -------
        BaseMethod
            A new BaseMethod object.
        """
        with open(dataFilename, 'r') as dataFile:
            if (dataFile.readline().strip() != '# Method'):
                raise ValueError('Invalid method file')
            
            dataFile.readlines(2)
            methodName = dataFile.readline().strip()
            dataFile.readlines(2)
            date = dataFile.readline().strip()
            dataFile.readlines(2)
            author = dataFile.readline().strip()
            
            dataFile.readlines(2)
            operations = []
            while True:
                line = dataFile.readline()
                if len(line) == 0:
                    break
                fields = line.split('.')
                if fields[0].isdigit():
                    name = fields[1].strip()
                    description = ''
                    while True:
                        line = dataFile.readline()
                        if len(line.strip()) == 0:
                            break
                        description += line
                    operations.append(BaseOperation(name, description))
            
            return BaseMethod(methodName, operations, date, author)
    
    @staticmethod
    def dumpToDataFile(method: BaseMethod, dataFilename: str):
        """
        Write genes to a data file (markdown).

        Parameters
        ----------
        method : BaseMethod
            A method to write to file.
        dataFilename : str
            Path to write the method.

        Returns
        -------
        None
        """
        dataFile = open(dataFilename, 'w')
        dataFile.write('# Method\n')
        dataFile.write('## Name\n{}\n'.format(method.name))
        dataFile.write('## Date\n{}\n'.format(method.date))
        dataFile.write('## Author\n{}\n'.format(method.author))
        dataFile.write('## Operations\n')
        dataFile.write('\n'.join('{}. {}:\n{}\n'.
                                 format(i + 1, X.name, X.description) 
                                 for i, X in enumerate(method.operations)))
        dataFile.close()
