#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug  4 20:07:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Table import BaseTabularfile
from model.quantity.Measure import BaseMeasure
from .Environment import BaseEnvironment


class BaseEnvironmentFactory:
    """
    The base class of factories for BaseEnvironment.
    """
    @staticmethod
    def createFromFile(dataFilename: str) -> list[BaseEnvironment]:
        """
        Create a BaseEnvironment object from a dictionary.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the environmental conditions.

        Returns
        -------
        list[BaseEnvironment]
            A list of BaseEnvironment objects.
        """
        dataFile = BaseTabularfile(dataFilename)
        columnNames = dataFile.columnNames()
        columnCount = len(columnNames)
        measureNames = columnNames[0::2]
        return [BaseEnvironment(set(BaseMeasure(name, values[j * 2], 
                                                unit = 
                                                values[j * 2 + 1] 
                                                if j * 2 + 1 < columnCount 
                                                else '') 
                                    for j, name in enumerate(measureNames)), 
                                name = 'condition {}'.format(str(i + 1))) 
                for i, values in enumerate(dataFile.getByRow(1))]
    
    @staticmethod
    def dumpToDataFile(environments: list[BaseEnvironment], dataFilename: str):
        """
        Write environmental conditions to a data file (TSV).

        Parameters
        ----------
        environmentMap : ExpressionDataset
            A list of environmental conditions to write to file.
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
                                           for Y in measureNames) 
                                for X in environments))
        dataFile.close()
