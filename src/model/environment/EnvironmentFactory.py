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
    def createFromLongTableFile(dataFilename: str) -> BaseEnvironment:
        """
        Create a BaseEnvironment object from a table file of long format.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the environmental conditions organized into long format.

        Returns
        -------
        BaseEnvironment
            A BaseEnvironment object.
        """
        dataFile = BaseTabularfile(dataFilename)
        return BaseEnvironment(set(BaseMeasure(values[0], values[1], 
                                               unit = 
                                               values[2] if len(values) > 2
                                               else '') 
                               for values in dataFile.getByRow(1)))
    
    @staticmethod
    def createFromWideTableFile(dataFilename: str) -> list[BaseEnvironment]:
        """
        Create BaseEnvironment objects from a table file of wide format.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the environmental conditions organized into wide format.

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
    def dumpToLongTableFile(environment: BaseEnvironment, dataFilename: str):
        """
        Write environmental conditions to a table file of long format.

        Parameters
        ----------
        environment : BaseEnvironment
            A BaseEnvironment object containing the environmental conditions 
            to write to a table (TSV) file, where the associated measures are 
            organized into long format.
        dataFilename : str
            Path to write the records.

        Returns
        -------
        None.
        """
        dataFile = open(dataFilename, 'w')
        dataFile.write('name\tvalue\tunit\n')
        dataFile.write('\n'.join('\t'.join((X.name, str(X.value), X.unit)) 
                                 for X in environment.conditions))
        dataFile.close()
    
    @staticmethod
    def dumpToWideTableFile(environments: list[BaseEnvironment], 
                            dataFilename: str):
        """
        Write environmental conditions to a table file of wide format.

        Parameters
        ----------
        environments: list[BaseEnvironment]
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
                                for X in environments))
        dataFile.close()
