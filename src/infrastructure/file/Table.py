#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug  4 20:15:03 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import csv


class BaseTabularfile:
    """
    The base class for parsing tabular text files.
    """
    def __init__(self, filename: str, delimiter = '\t'):
        """
        Initialize a BaseTabularfile object.

        Parameters
        ----------
        filename : str
            The name of the tabular file.
        delimiter : str, optional
            The delimiter of values in a row. The default is TAB.

        Returns
        -------
        None.
        """
        self.filename = filename
        self.delimiter = delimiter
    
    @staticmethod
    def convertType(value: str) -> object:
        """
        Convert a string to the corresponding numeric value whenever possible.

        Parameters
        ----------
        value : str
            A string containing potential numeric values.

        Returns
        -------
        object
            An object of type "str", "int" or "float".
        """
        if '.' in value:
            try:
                return float(value)
            except:
                return value
        try:
            return int(value)
        except:
            return value
    
    def columnNames(self) -> list[str]:
        """
        Get the name of all columns in the file.

        Returns
        -------
        list[str]
            A list of strings representing the column names.
        """
        with open(self.filename, 'r') as dataFile:
            data = csv.reader(dataFile, delimiter = self.delimiter)
            return next(data)
    
    def getByRow(self, startingRowIndex = 0) -> list[tuple[str]]:
        """
        Get all rows.

        Returns
        -------
        list[tuple[str]]
            A list of tuples of strings representing the parsed values of each 
            row. The length of the list equals to the number of rows, and 
            the length of each tuple equals to the number of columns.
        """
        with open(self.filename, 'r') as parameterFile:
            data = csv.reader(parameterFile, delimiter = self.delimiter)
            while startingRowIndex > 0:
                next(data)
                startingRowIndex -= 1
            return [tuple(self.convertType(Y) for Y in X) for X in data]
    
    def getIdentifiableRows(self, idColumnName = 'ID') -> dict[str,tuple[str]]:
        """
        Get all rows with identities.

        Parameters
        ----------
        idColumnName : str, optional
            A string indicating the name of the column containing the identity 
            of each possible choice of values (raws). The default is 'ID'.

        Returns
        -------
        dict[str, tuple[str]]
            A dictionary of strings pointing to tuples of strings representing 
            the parsed values of each row. The length of the dictionary equals 
            to the number of rows, and the length of each tuple equals to 
            the number of columns.
        """
        columnNames = tuple()
        parametersList = []
        with open(self.filename, 'r') as parameterFile:
            data = csv.reader(parameterFile, delimiter = self.delimiter)
            columnNames = next(data)
            parametersList = list(data)
            if idColumnName in columnNames:
                idColumnIndex = columnNames.index(idColumnName)
                columnNames = [X for i, X in enumerate(columnNames) 
                               if i != idColumnIndex]
            else:
                raise ValueError('Column of name "{}" not found in the file'.
                                 format(idColumnName))
        
        return dict(zip((X[idColumnIndex] for X in parametersList), 
                        (tuple(self.convertType(Y) for i, Y in enumerate(X)) 
                         for X in parametersList)))
