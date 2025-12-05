#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 17:24:32 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Measurement import BaseMeasurement
from .PropertyCollection import PropertyList, ConditionalProperty
from .PropertyFactory import BasePropertyFactory


class PropertyListFactory:
    """
    The factory for PropertyList.
    """
    @staticmethod
    def createFromMeasurements(measurements: list[BaseMeasurement], 
                               statistics: str = 'mean') \
                              -> PropertyList:
        """
        Construct a list of part properties from a list of measures.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of experimental measurements.
        statistics : str, optional
            A statistical function, either 'mean' or 'median', to convert 
            multiple instances of a physical quantity into a single instance.
            The default is 'mean'.

        Returns
        -------
        PropertyList
            A new list of properties.
        """
        factory = BasePropertyFactory()
        measureNames = set(X.result.name for X in measurements)
        return PropertyList({factory.createFromMeasures([Y.result 
                                                         for Y in measurements 
                                                         if Y.result.name==X], 
                                                        statistics=statistics) 
                             for X in measureNames})
    
    @staticmethod
    def updateFromMeasurements(collection: PropertyList, 
                               measurements: list[BaseMeasurement], 
                               statistics: str = 'mean', 
                               newDataWeight: float = 1.0) \
                              -> PropertyList:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        collection : PropertyList
            A collection of properties to update.
        measurements : list[BaseMeasurement]
            A list of experimental measurements.
        statistics : str, optional
            A statistical function, either 'mean' or 'median', to convert 
            multiple instances of a physical quantity into a single instance.
            The default is 'mean'.
        newDataWeight : float, optional
            The weight of new data (**measures**) when updating the existing 
            value of the property; the weight must be greater than 0 and lower 
            than 1.0.
            The default is 1.0, i.e. ignore the existing value completely.

        Returns
        -------
        PropertyList
            An updated property collection.
        """
        collection = collection.clone()
        factory = BasePropertyFactory()
        measureNames = set(X.result.name for X in measurements)
        for measureName in measureNames:
            newMeasures = [X.result for X in measurements 
                           if X.result.name==measureName]
            oldProperties = collection.getByMeasure(measureName)
            if len(oldProperties) > 0:
                for property in oldProperties:
                    collection.update(property, 
                                      factory.updateFromMeasures(
                                                  property, newMeasures,
                                                  statistics, newDataWeight))
            else:
                collection.add(factory.createFromMeasures(newMeasures, 
                                                          statistics = 
                                                          statistics))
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
    def namesFromMeasurements(measurements: list[BaseMeasurement]) -> set[str]:
        """
        Determine the name of properties from relevant measurements.

        Parameters
        ----------
        measures : list[BaseMeasurement]
            A list of experimental measurements.

        Returns
        -------
        set[str]
            A set of property names pertaining to the measurements.
        """
        return BasePropertyFactory.namesFromMeasures([X.result 
                                                      for X in measurements])
    
    def createFromMeasurements(self, measurements: list[BaseMeasurement], 
                               name: str = None, statistics: str = 'mean') \
                              -> ConditionalProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of experimental measurements.
        name : str or NoneType, optional
            A string representing the name of the new property, or None if 
            the name shall be automatically determined from the measurements.
            The default is None.
        statistics : str, optional
            A statistical function, either 'mean' or 'median', to convert 
            multiple instances of a physical quantity into a single instance.
            The default is 'mean'.

        Returns
        -------
        ConditionalProperty
            A new conditional property.
        """
        if name is None:
            name = BasePropertyFactory.nameFromMeasures(
                                            [X.result for X in measurements])
        environments = set(X.environment for X in measurements)
        return ConditionalProperty(name, 
                                   {X: 
                                    PropertyListFactory.createFromMeasurements(
                                           [Y for Y in measurements 
                                            if X == Y.environment], 
                                           statistics = statistics) 
                                    for X in environments})
    
    def updateFromMeasurements(self, collection: ConditionalProperty, 
                               measurements: list[BaseMeasurement], 
                               statistics: str = 'mean', 
                               newDataWeight: float = 1.0) \
                              -> ConditionalProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        collection : ConditionalProperty
            A conditional property to update.
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        statistics : str, optional
            A statistical function, either 'mean' or 'median', to convert 
            multiple instances of a physical quantity into a single instance.
            The default is 'mean'.
        newDataWeight : float, optional
            The weight of new data (**measures**) when updating the existing 
            value of the property; the weight must be greater than 0 and lower 
            than 1.0.
            The default is 1.0, i.e. ignore the existing value completely.

        Returns
        -------
        ConditionalProperty
            An updated conditional property.
        """
        collection = collection.clone()
        environments = set(X.environment for X in measurements)
        for environment in environments:
            newMeasurements = [X for X in measurements 
                               if X.environment == environment]
            if environment in collection.environments():
                properties = collection.getProperties(environment)
                newProperties = PropertyListFactory.updateFromMeasurements(
                                                            properties, 
                                                            newMeasurements)
            else:
                newProperties = PropertyListFactory.createFromMeasurements(
                                                            newMeasurements)
            collection.setProperties(newProperties, environment)
        return collection
