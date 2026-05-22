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
from model.quantity.MeasureCollection import MeasureList
from .Functionality import \
    BaseFunctionality, PromoterFunctionality, \
    RbsFunctionality, TerminatorFunctionality, CdsFunctionality, \
    EnzymeFunctionality, TranscriptionFactorFunctionality
from .DerivedPropertyFactory import \
    BaseStrengthFactory, RelativeStrengthFactory, \
    RelativePromoterStrengthFactory, RelativeRbsStrengthFactory, \
    RelativeTerminatorStrengthFactory
from .DerivedPropertyMapper import DerivedPropertyMapper
from .Property import BaseProperty, RelativeProperty
from .PropertyCollection import ConditionalProperty
from .PropertyFactory import BasePropertyFactory, RelativePropertyFactory
from .PropertyMapper import BasePropertyMapper
from .PropertyModelFactory import BasePropertyModelFactory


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
        return ['promoter', 'RBS', 'CDS', 'terminator', 'enzyme', 'TF']
    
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
        elif simplifiedName == 'terminator':
            return TerminatorFunctionality()
        elif simplifiedName == 'enzyme':
            return EnzymeFunctionality()
        elif simplifiedName == 'tf':
            return TranscriptionFactorFunctionality()
        elif simplifiedName == 'cds':
            return CdsFunctionality()
        else:
            return BaseFunctionality(name)
    
    @staticmethod
    def createFromFile(name: str, functionalityFilename: str, 
                       measures: MeasureList = None) -> BaseFunctionality:
        """
        Create a BaseFunctionality object from a data file.

        Parameters
        ----------
        name : str
            The name of a functionality.
        functionalityFilename : str
            A string representing the path to a table (TSV) file containing 
            the properties associated with the functionality.
        measures : MeasureList or NoneType, optional
            A MeasureList object holding the details about ordered measures 
            for part properties, or None if the measures shall be directly 
            read from the functionality file .
            The default is None.

        Returns
        -------
        BaseFunctionality
            A new BaseFunctionality object.
        """
        # Create an empty functionality
        functionality = BaseFunctionalityFactory.createFromName(name)
        
        # Parse the structure of the functionality file
        functionalityFile = BaseTabularfile(functionalityFilename)
        columnNames = functionalityFile.columnNames()
        missingColumnNames = [X 
                              for X in ('property', 'name', 'value', 'unit', 
                                        'conditions') 
                              if X not in columnNames]
        if len(missingColumnNames) > 0:
            raise ValueError('missing column "{}" in data file "{}"'.
                             format(', '.join(missingColumnNames), 
                                    functionalityFilename))
        propertyColumnIndex = columnNames.index('property')
        nameColumnIndex = columnNames.index('name')
        valueColumnIndex = columnNames.index('value')
        unitColumnIndex = columnNames.index('unit')
        conditionColumnIndex = columnNames.index('conditions')
        if 'measure' in columnNames and measures is not None:
            measureColumnIndex = columnNames.index('measure')
        else:
            measureColumnIndex = None
        if 'reference' in columnNames:
            referenceColumnIndex = columnNames.index('reference')
        else:
            referenceColumnIndex = None
        if 'calibration' in columnNames:
            calibrationColumnIndex = columnNames.index('calibration')
        else:
            calibrationColumnIndex = None
        
        # Fill the functionality with property data
        propertyData = functionalityFile.getByRow(1)
        propertyNames = sorted(set(X[propertyColumnIndex] 
                                   for X in propertyData))
        for name in propertyNames:
            # Group properties by thier names
            propertyCollection = ConditionalProperty(name)
            for data in propertyData:
                if data[propertyColumnIndex] == name:
                    if measureColumnIndex is not None:
                        measure = measures[data[measureColumnIndex]]
                    else:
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
                    
                    environment = BaseEnvironment.fromDict(
                                        json.loads(data[conditionColumnIndex]))
                    properties = propertyCollection.getProperties(environment)
                    properties.add(property)
                    propertyCollection.setProperties(properties, environment)
            
            # Attach all properties to one model for the moment
            # Assignment to different models shall be done in the future
            modelUpdated = False
            for model in functionality.models:
                if model.hasProperty(name):
                    model.setProperty(propertyCollection)
                    modelUpdated = True
            if not modelUpdated:
                model = BasePropertyModelFactory.createFromProperty(
                                                            propertyCollection)
                functionality.models.append(model)
        
        return functionality
    
    @staticmethod
    def dumpToFile(functionality: BaseFunctionality, 
                   functionalityFilename: str) -> MeasureList:
        """
        Write functionalities to a data file (TSV).

        Parameters
        ----------
        functionality: BaseFunctionality
            The part functionality to write to file.
        functionalityFilename : str
            Path to write the records.

        Returns
        -------
        MeasureList
            A MeasureList object holding the details about ordered measures 
            for part properties.
        """
        propertyCollections = [Y 
                               for X in functionality.models 
                               for Y in X.getAllProperties()]
        
        measures = MeasureList([X.value 
                                for collection in propertyCollections
                                for X in collection.getAll()])
        
        with open(functionalityFilename, 'w') as functionalityFile:
            functionalityFile.write('property\tmeasure\tname\tvalue\tunit\t'
                                    'reference\tcalibration\tconditions\n')
            functionalityFile.write('\n'.
                                    join('{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}'.
                                         format(collection.name, 
                                                measures.index(property.value),
                                                property.value.name, 
                                                str(property.value.value), 
                                                property.value.unit, 
                                                property.referenceID 
                                                if isinstance(property, 
                                                              RelativeProperty)
                                                else '', 
                                                property.calibrationID, 
                                                json.dumps(environment.
                                                           toDict())) 
                                         for collection in propertyCollections 
                                         for environment, properties in 
                                             collection.items()
                                         for property in properties))
        
        return measures
    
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
