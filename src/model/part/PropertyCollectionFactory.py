#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 17:24:32 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from model.experiment.Measurement import BaseMeasurement
from .PropertyCollection import PropertyList, ConditionalProperty
from .PropertyFactory import BasePropertyFactory


class PropertyListFactory:
    """
    The factory for PropertyList.
    """
    @staticmethod
    def createFromMeasurements(measurements: list[BaseMeasurement], 
                               factory: BasePropertyFactory) -> PropertyList:
        """
        Construct a list of part properties from a list of measures.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of experimental measurements.
        factory : BasePropertyFactory
            A BasePropertyFactory object used to create each property from 
            pertaining measurements.

        Returns
        -------
        PropertyList
            A new list of properties.
        """
        measureNames = set(X.result.name for X in measurements)
        return PropertyList({factory.createFromMeasures([Y.result 
                                                         for Y in measurements 
                                                         if Y.result.name==X]) 
                             for X in measureNames})
    
    @staticmethod
    def updateFromMeasurements(collection: PropertyList, 
                               measurements: list[BaseMeasurement], 
                               factory: BasePropertyFactory) -> PropertyList:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        collection : PropertyList
            A collection of properties to update.
        measurements : list[BaseMeasurement]
            A list of experimental measurements.

        Returns
        -------
        PropertyList
            An updated property collection.
        """
        collection = collection.clone()
        measureNames = set(X.result.name for X in measurements)
        for measureName in measureNames:
            newMeasures = [X.result for X in measurements 
                           if X.result.name==measureName]
            oldProperties = collection.getByMeasure(measureName)
            if len(oldProperties) > 0:
                for property in oldProperties:
                    collection.update(property, 
                                      factory.updateFromMeasures(property, 
                                                                 newMeasures))
            else:
                collection.add(factory.createFromMeasures(newMeasures))
        return collection

class ConditionalPropertyFactory:
    """
    The factory for ConditionalProperty.
    """
    def __init__(self):
        """
        Initialize a ConditionalPropertyFactory object.

        Returns
        -------
        None.
        """
        pass
    
    @staticmethod
    def namesFromMeasurements(measurements: list[BaseMeasurement]) -> \
                             dict[str, list[BaseMeasurement]]:
        """
        Determine the name of properties from relevant measurements.

        Parameters
        ----------
        measures : list[BaseMeasurement]
            A list of experimental measurements.

        Returns
        -------
        dict[str, list[BaseMeasurement]]
            A dictionary of strings pointing to lists of BaseMeasurement 
            objects, representing the mapping between measurementss and 
            the pertaining property names.
        """
        mapping = BasePropertyFactory.namesFromMeasures([X.result for X in 
                                                         measurements])
        return {X: [next(iter(M for M in measurements if M.result is Z)) 
                    for Z in Y] 
                for X, Y in mapping.items()}
    
    def createFromMeasurements(self, measurements: list[BaseMeasurement], 
                               factoryMap: dict[BaseEnvironment, 
                                                BasePropertyFactory], 
                               name: str = None) -> ConditionalProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of experimental measurements.
        factoryMap : dict[BaseEnvironment, BasePropertyFactory]
            A dictionary of BaseEnvironment objects pointing to 
            BasePropertyFactory objects, representing the factory to create 
            each property from pertaining measurements under various 
            environmental conditions.
        name : str or NoneType, optional
            A string representing the name of the new property, or None if 
            the name shall be automatically determined from the measurements.
            The default is None.

        Returns
        -------
        ConditionalProperty
            A new conditional property.
        """
        environments = set(X.environment for X in measurements 
                           if X.environment in factoryMap)
        measurementsMap = {X: [Y for Y in measurements if Y.environment == X] 
                           for X in environments}
        if name is None:
            names = [factoryMap[X].nameFromMeasures([Z.result for Z in Y]) 
                     for X, Y in measurementsMap.items()]
            name = names[0]
        return ConditionalProperty(name, 
                                   {X: 
                                    PropertyListFactory.
                                    createFromMeasurements(Y, factoryMap[X]) 
                                    for X, Y in measurementsMap.items()})
    
    def updateFromMeasurements(self, collection: ConditionalProperty, 
                               measurements: list[BaseMeasurement], 
                               factoryMap: dict[BaseEnvironment, 
                                                BasePropertyFactory]) \
                              -> ConditionalProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        collection : ConditionalProperty
            A conditional property to update.
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        factoryMap : dict[BaseEnvironment, BasePropertyFactory]
            A dictionary of BaseEnvironment objects pointing to 
            BasePropertyFactory objects, representing the factory to create 
            each property from pertaining measurements under various 
            environmental conditions.

        Returns
        -------
        ConditionalProperty
            An updated conditional property.
        """
        collection = collection.clone()
        environments = set(X.environment for X in measurements 
                           if X.environment in factoryMap)
        for environment in environments:
            newMeasurements = [X for X in measurements 
                               if X.environment == environment]
            if environment in collection.environments():
                properties = collection.getProperties(environment)
                newProperties = PropertyListFactory.updateFromMeasurements(
                        properties, newMeasurements, factoryMap[environment])
            else:
                newProperties = PropertyListFactory.createFromMeasurements(
                                    newMeasurements, factoryMap[environment])
            collection.setProperties(newProperties, environment)
        return collection
