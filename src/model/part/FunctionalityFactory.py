#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jul 22 22:59:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from infrastructure.file.Table import BaseTabularfile
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from .Functionality import \
    BaseFunctionality, PromoterFunctionality, \
    RbsFunctionality, TerminatorFunctionality
from .Property import BaseProperty
from .PropertyCollection import ConditionalProperty


class BaseFunctionalityFactory:
    """
    The base class of factories for BaseFunctionality.
    """
    @staticmethod
    def availableFunctionality() -> list[str]:
        """
        Get the supported functionalities.

        Returns
        -------
        list[str]
            A list of string representing the supported functionalities.
        """
        return ['promoter', 'RBS', 'terminator']
    
    @staticmethod
    def createFromName(name: str) -> BaseFunctionality:
        """
        Create a BaseFunctionality object based on the functionality name.

        Parameters
        ----------
        name : str
            The name of a functionality.

        Returns
        -------
        BaseFunctionality
            A new BaseFunctionality object.
        """
        name = name.strip().lower()
        if name == 'promoter':
            return PromoterFunctionality()
        elif name == 'rbs':
            return RbsFunctionality()
        elif name == 'terminator':
            return TerminatorFunctionality()
        else:
            return BaseFunctionality()
    
    @staticmethod
    def createFromFile(dataFilename: str, name: str) -> BaseFunctionality:
        """
        Create a BaseFunctionality object from a data file.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the measured quantities.
        name : str
            The name of a functionality.

        Returns
        -------
        BaseFunctionality
            A new BaseFunctionality object.
        """
        functionality = BaseFunctionalityFactory.createFromName(name)
        
        dataFile = BaseTabularfile(dataFilename)
        columnNames = dataFile.columnNames()
        missingColumnNames = [X 
                              for X in ('property', 'name', 'value', 'unit', 
                                        'conditions') 
                              if X not in columnNames]
        if len(missingColumnNames) > 0:
            raise ValueError('missing column "{}" in data file "{}"'.
                             format(', '.join(missingColumnNames), 
                                    dataFilename))
        propertyColumnIndex = columnNames.index('property')
        nameColumnIndex = columnNames.index('name')
        valueColumnIndex = columnNames.index('value')
        unitColumnIndex = columnNames.index('unit')
        conditionColumnIndex = columnNames.index('conditions')
        
        properties = dataFile.getByRow(1)
        propertyNames = sorted(set(X[propertyColumnIndex] for X in properties))
        for name in propertyNames:
            propertyGroup = [X for X in properties 
                             if X[propertyColumnIndex] == name]
            functionality.properties[name] = \
                ConditionalProperty(name, 
                                    {BaseEnvironment.fromDict(
                                        json.loads(X[conditionColumnIndex])): 
                                     BaseProperty(name, 
                                         BaseMeasure(X[nameColumnIndex], 
                                                     X[valueColumnIndex], 
                                                     X[unitColumnIndex]))  
                                     for X in propertyGroup})
        
        return functionality
    
    @staticmethod
    def dumpToDataFile(functionality: BaseFunctionality, dataFilename: str):
        """
        Write functionalities to a data file (TSV).

        Parameters
        ----------
        functionality: BaseFunctionality
            The part functionality to write to file.
        dataFilename : str
            Path to write the records.

        Returns
        -------
        None
        """
        dataFile = open(dataFilename, 'w')
        
        dataFile.write('property\tname\tvalue\tunit\tconditions\n')
        dataFile.write('\n'.join('{}\t{}\t{}\t{}\t{}'.
                                 format(name, 
                                        property.value.name, 
                                        property.value.value, 
                                        property.value.unit, 
                                        json.dumps(environment.toDict())) 
                                for name, properties in 
                                    functionality.properties.items()
                                for environment, property in 
                                    properties.propertyMap.items()))
        dataFile.close()
