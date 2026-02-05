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


class ConditionalPropertyFactory:
    """
    The factory for ConditionalProperty.
    """
    @staticmethod
    def createFromMeasurements(measurements: list[BaseMeasurement], 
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
        propertyMap = {X: 
                       PropertyList({factoryMap[X].createFromMeasures(
                                                       [Z.result for Z in Y])})
                       for X, Y in measurementsMap.items()}
        if name is None:
            names = [Y.name for X in propertyMap.values() for Y in X]
            name = names[0]
        return ConditionalProperty(name, propertyMap)
    
    @staticmethod
    def updateFromMeasurements(collection: ConditionalProperty, 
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
            factory = factoryMap[environment]
            relevantMeasures = [X.result for X in measurements 
                                if X.environment == environment]
            newProperty = factory.createFromMeasures(relevantMeasures)
            if environment in collection.environments():
                properties = collection.getProperties(environment)
                if properties.exist(newProperty.name):
                    for oldProperty in properties.getByName(newProperty.name):
                        properties.update(oldProperty, newProperty)
                else:
                    properties.add(newProperty)
            else:
                properties = PropertyList({newProperty})
            collection.setProperties(properties, environment)
        return collection
