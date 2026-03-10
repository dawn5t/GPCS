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
from .DerivedPropertyFactory import \
    BaseStrengthFactory, RelativeStrengthFactory, \
    RelativePromoterStrengthFactory, RelativeRbsStrengthFactory, \
    RelativeTerminatorStrengthFactory
from .DerivedPropertyMapper import DerivedPropertyMapper
from .Property import BaseProperty, RelativeProperty
from .PropertyCollection import PropertyList, ConditionalProperty
from .PropertyMapper import BasePropertyMapper
from .PropertyFactory import BasePropertyFactory, RelativePropertyFactory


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
        return ['promoter', 'RBS', 'CDS', 'terminator']
    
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
        simplifiedName = name.strip().lower()
        if simplifiedName == 'promoter':
            return PromoterFunctionality()
        elif simplifiedName == 'rbs':
            return RbsFunctionality()
        elif simplifiedName == 'cds':
            return BaseFunctionality('CDS')
        elif simplifiedName == 'terminator':
            return TerminatorFunctionality()
        else:
            return BaseFunctionality(name)
    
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
        if 'reference' in columnNames:
            referenceColumnIndex = columnNames.index('reference')
        else:
            referenceColumnIndex = None
        if 'calibration' in columnNames:
            calibrationColumnIndex = columnNames.index('calibration')
        else:
            calibrationColumnIndex = None
        
        propertyData = dataFile.getByRow(1)
        propertyNames = sorted(set(X[propertyColumnIndex] 
                                   for X in propertyData))
        for name in propertyNames:
            propertyMap = {}
            for data in propertyData:
                if data[propertyColumnIndex] == name:
                    environment = BaseEnvironment.fromDict(
                                        json.loads(data[conditionColumnIndex]))
                    measure = BaseMeasure(data[nameColumnIndex], 
                                          data[valueColumnIndex], 
                                          data[unitColumnIndex])
                    if referenceColumnIndex is not None and \
                       type(data[referenceColumnIndex]) == int:
                        property = RelativeProperty(name, measure, 
                                                    data[referenceColumnIndex])
                    else:
                        property = BaseProperty(name, measure)
                    if calibrationColumnIndex is not None and \
                       type(data[calibrationColumnIndex]) == int:
                        property.calibrationID = data[calibrationColumnIndex]
                    if environment not in propertyMap:
                        propertyMap[environment] = PropertyList({property})
                    else:
                        propertyMap[environment].add(property)
            
            functionality.properties[name] = ConditionalProperty(name, 
                                                                 propertyMap)
        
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
        
        dataFile.write('property\tname\tvalue\tunit\treference\t'
                       'calibration\tconditions\n')
        dataFile.write('\n'.join('{}\t{}\t{}\t{}\t{}\t{}\t{}'.
                                 format(name, 
                                        property.value.name, 
                                        property.value.value, 
                                        property.value.unit, 
                                        property.referenceID 
                                        if isinstance(property, 
                                                      RelativeProperty) 
                                        else '', 
                                        property.calibrationID, 
                                        json.dumps(environment.toDict())) 
                                for name, propertiesMap in 
                                    functionality.properties.items()
                                for environment, properties in 
                                    propertiesMap.items()
                                for property in properties))
        dataFile.close()
    
    @staticmethod
    def getPropertyFactory(functionality: BaseFunctionality, propertyName: str,
                           sourceMeasures: list[str] = None) \
                          -> BasePropertyFactory:
        """
        Get the factory for a specific type of property.

        Parameters
        ----------
        functionality : BaseFunctionality
            A BaseFunctionality object indicating the type of 
            the functionality associated with the properties to create.
        propertyName : str
            The name of the properties to create.
        sourceMeasures : list[str] or NoneType
            The name of the measures from which relevant measures could be 
            calculated, or None if all measures shall be mapped.
            The default is None.

        Returns
        -------
        BasePropertyFactory
            A BasePropertyFactory object for creating the specified type of 
            properties.
        """
        if propertyName == 'strength':
            factory = BaseStrengthFactory()
        else:
            factory = BasePropertyFactory(BasePropertyMapper([propertyName]))
        
        if isinstance(factory.mapper, DerivedPropertyMapper) and \
           sourceMeasures is not None and len(sourceMeasures) > 0:
            factory.mapper.setSourceMeasures(sourceMeasures)
        
        return factory
    
    @staticmethod
    def getRelativePropertyFactory(baseFactory: BasePropertyFactory, 
                                   functionality: BaseFunctionality) -> \
                                  type[RelativePropertyFactory]:
        """
        Get the factory for a specific type of relative property.

        Parameters
        ----------
        baseFactory : BasePropertyFactory
            A BasePropertyFactory object used to create the base strengths 
            from which relative strengths are calculated.
        functionality : BaseFunctionality
            A BaseFunctionality object indicating the type of 
            the functionality associated with the properties to create.
        propertyName : str
            The name of the properties to create.

        Returns
        -------
        type[RelativePropertyFactory]
            A type object for RelativePropertyFactory objects for creating 
            relative properties.
        """
        if isinstance(baseFactory, BaseStrengthFactory):
            if functionality.name == 'Promoter':
                return RelativePromoterStrengthFactory
            if functionality.name == 'RBS':
                return RelativeRbsStrengthFactory
            if functionality.name == 'Terminator':
                return RelativeTerminatorStrengthFactory
            return RelativeStrengthFactory
        return RelativePropertyFactory
