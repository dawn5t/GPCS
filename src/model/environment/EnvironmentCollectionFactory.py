#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri May  1 20:39:44 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


from infrastructure.file.Table import BaseTabularfile
from model.quantity.Measure import BaseMeasure
from .Environment import BaseEnvironment
from .EnvironmentCollection import EnvironmentList


class EnvironmentListFactory:
    """
    The factory class for EnvironmentList classes.
    """
    @staticmethod
    def createFromWideTableFile(dataFilename: str) -> EnvironmentList:
        """
        Create BaseEnvironment objects from a table file of wide format.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the environmental conditions organized into wide format.

        Returns
        -------
        EnvironmentList
            A list of ordered collections of environmental conditions.
        """
        return EnvironmentList(EnvironmentListFactory.readSourceEnvironments(dataFilename))

    @staticmethod
    def readSourceEnvironments(dataFilename: str) -> list[BaseEnvironment]:
        """Read the physical rows before EnvironmentList deduplicates their contents."""
        dataFile = BaseTabularfile(dataFilename)
        columnNames = dataFile.columnNames()
        columnCount = len(columnNames)
        measureNames = columnNames[0::2]
        return [
            BaseEnvironment(
                {BaseMeasure(name, values[index * 2],
                             values[index * 2 + 1] if index * 2 + 1 < columnCount else '')
                 for index, name in enumerate(measureNames)},
                name=f'condition {position + 1}',
            )
            for position, values in enumerate(dataFile.getByRow(1))
        ]
    
    @staticmethod
    def dumpToWideTableFile(environments: EnvironmentList, dataFilename: str):
        """
        Write environmental conditions to a table file of wide format.

        Parameters
        ----------
        environments: EnvironmentList
            A list of environmental conditions to write to a table (TSV) file, 
            where the associated measures are organized into wide format.
        dataFilename : str
            Path to write the records.

        Returns
        -------
        None.
        """
        dataFile = open(dataFilename, 'w')
        measureNames = sorted(set(Y 
                                  for X in environments 
                                  for Y in X.conditionNames()))
        dataFile.write('\t'.join('{}\tunit({})'.format(X, X) 
                                 for X in measureNames) + '\n')
        dataFile.write('\n'.join('\t'.join('{}\t{}'.format(X[Y].value, 
                                                           X[Y].unit) 
                                           if Y in X.conditionNames() 
                                           else '\t' 
                                           for Y in measureNames) 
                                 if len(measureNames) > 0
                                 else '\t'
                                 for X in environments))
        dataFile.close()
