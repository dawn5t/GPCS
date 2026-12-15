#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug  4 20:15:03 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import csv
from collections.abc import Sequence
from .Encoding import FileEncodingContextManager

CSV_NULL_TEXT: tuple[str, ...] = ('None', 'none')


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
    
    def getByRow(self, startingRowIndex: int = 0) -> list[tuple[object]]:
        """
        Get all rows.

        Parameters
        ----------
        startingRowIndex : int, optional
            The index of the first row to parse.
            The default is 0, i.e. parse from the first row.
        
        Returns
        -------
        list[tuple[object]]
            A list of tuples of objects representing the parsed values (of 
            type "int", "float" or "str") of each row. The length of the list 
            equals to the number of rows, and the length of each tuple equals 
            to the number of columns.
        """
        with open(self.filename, 'r') as dataFile:
            data = csv.reader(dataFile, delimiter = self.delimiter)
            while startingRowIndex > 0:
                next(data)
                startingRowIndex -= 1
            return [tuple(self.convertType(Y) for Y in X) for X in data]
    
    def getIdentifiableRows(self, idColumnName = 'ID') \
                           -> dict[str, tuple[object]]:
        """
        Get all rows with identities.

        Parameters
        ----------
        idColumnName : str, optional
            A string indicating the name of the column containing the identity 
            of each possible choice of values (raws). The default is 'ID'.

        Returns
        -------
        dict[str, tuple[object]]
            A dictionary of strings pointing to tuples of objects representing 
            the parsed values (of type "int", "float" or "str")of each row. 
            The length of the dictionary equals to the number of rows, and 
            the length of each tuple equals to the number of columns.
        """
        columnNames = tuple()
        valuesList = []
        with open(self.filename, 'r') as dataFile:
            data = csv.reader(dataFile, delimiter = self.delimiter)
            columnNames = next(data)
            valuesList = list(data)
            if idColumnName in columnNames:
                idColumnIndex = columnNames.index(idColumnName)
                columnNames = [X for i, X in enumerate(columnNames) 
                               if i != idColumnIndex]
            else:
                raise ValueError('Column of name "{}" not found in the file'.
                                 format(idColumnName))
        
        return dict(zip((X[idColumnIndex] for X in valuesList), 
                        (tuple(self.convertType(Y) for Y in X) 
                         for X in valuesList)))

class MeasuredValue:
    """
    The container class holding a value and its unit (measure).
    """
    def __init__(self, value: object, unit: str = ''):
        """
        Initialize a MeasuredValue object.

        Parameters
        ----------
        value : object
            An object of type "int", "float" or "str" representing a value.
        unit : str, optional
            The unit of the value. The default is an empty string.

        Returns
        -------
        None.
        """
        self.value = value
        self.unit = unit
    
    def __eq__(self, other: "MeasuredValue") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : MeasuredValue
            A MeasuredValue object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.value == other.value and \
               self.unit == other.unit

class MeasuredTableFile(BaseTabularfile):
    """
    The class for parsing tabular files containing values with units.
    """
    def __init__(self, filename: str, delimiter = '\t', 
                 encodings: list[str] = None):
        """
        Initialize a MeasuredTableFile object.

        Parameters
        ----------
        filename : str
            The name of the tabular file.
        delimiter : str, optional
            The delimiter of values in a row. The default is TAB.
        encodings : list[str] or NoneType, optional
            A list of strings representing the possible encoding formats to  
            try when reading texts from the file, or None if the default 
            encoding shall be used.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(filename, delimiter)
        self.encodings = encodings or [None]
    
    @staticmethod
    def parseValueWithUnit(value: str, 
                           noneValues: Sequence[str] = CSV_NULL_TEXT) -> \
                          MeasuredValue:
        """
        Parse a string as a numeric value with a unit (measure).

        Parameters
        ----------
        value : str
            A string representing a value with a unit.
        noneValues : list[str], optional
            Specific strings to be parsed as None.
            The default is ['None', 'none'].

        Returns
        -------
        MeasuredValue
            A MeasuredValue object representing the parsed numeric value and 
            the associated unit (if any).
        """
        if value in noneValues:
            return MeasuredValue(None, '')
        
        nonNumericPosition = next(iter(i for i, X in enumerate(value) 
                                       if not (X.isdecimal() or 
                                               i == 0 and 
                                               X in ('.', '+', '-') or 
                                               i > 0 and 
                                               X in ('.','e','E','+','-'))), 
                                  None)
        if nonNumericPosition is None or nonNumericPosition == 0:
            return MeasuredValue(BaseTabularfile.convertType(value.strip()),'')
        return MeasuredValue(BaseTabularfile.
                             convertType(value[:nonNumericPosition]), 
                             value[nonNumericPosition:].strip())
    
    def getByRow(self, startingRowIndex = 0) -> list[tuple[MeasuredValue]]:
        """
        Overrides BaseTabularfile.getByRow().
        """
        with FileEncodingContextManager(self.filename, self.encodings) as file:
            data = csv.reader(file, delimiter = self.delimiter)
            while startingRowIndex > 0:
                next(data)
                startingRowIndex -= 1
            return [tuple(self.parseValueWithUnit(Y) for Y in X) for X in data]
    
    def getIdentifiableRows(self, idColumnName = 'ID') \
                           -> dict[str, tuple[MeasuredValue]]:
        """
        Overrides BaseTabularfile.getIdentifiableRows().
        """
        columnNames = tuple()
        valuesList = []
        with FileEncodingContextManager(self.filename, self.encodings) as file:
            data = csv.reader(file, delimiter = self.delimiter)
            columnNames = next(data)
            valuesList = list(data)
            if idColumnName in columnNames:
                idColumnIndex = columnNames.index(idColumnName)
                columnNames = [X for i, X in enumerate(columnNames) 
                               if i != idColumnIndex]
            else:
                raise ValueError('Column of name "{}" not found in the file'.
                                 format(idColumnName))
        
        return dict(zip((X[idColumnIndex] for X in valuesList), 
                        (tuple(self.parseValueWithUnit(Y) for Y in X) 
                         for X in valuesList)))
