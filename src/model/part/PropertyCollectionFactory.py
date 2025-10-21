#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 17:24:32 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Measurement import BaseMeasurement
from .PropertyCollection import ConditionalProperty
from .PropertyException import \
    PropertyNotDeterminedException, PropertyNameAmbiguousException
from .PropertyFactory import BasePropertyFactory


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
                               statistics: str = 'mean') \
                              -> ConditionalProperty:
        """
        Construct a part property from a list of measures.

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
        ConditionalProperty
            A new conditional property.
        """
        factory = BasePropertyFactory()
        name = factory.nameFromMeasures([X.result for X in measurements])
        environments = set(X.environment for X in measurements)
        return ConditionalProperty(name, 
                                   {X: factory.createFromMeasures(
                                           [Y.result for Y in measurements 
                                            if X == Y.environment], 
                                           statistics = statistics) 
                                    for X in environments})
    
    def updateFromMeasurements(self, property: ConditionalProperty, 
                               measurements: list[BaseMeasurement], 
                               statistics: str = 'mean', 
                               newDataWeight: float = 1.0) \
                              -> ConditionalProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        property : ConditionalProperty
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
        newProperty: ConditionalProperty = property.clone()
        factory = BasePropertyFactory()
        environments = set(X.environment for X in measurements)
        for environment in environments:
            newProperty.setProperty(factory.updateFromMeasures(
                                        property.getProperty(environment), 
                                        [X.result for X in measurements 
                                         if X.environment == environment and 
                                            X.result.name == property.name], 
                                        statistics = statistics, 
                                        newDataWeight = newDataWeight), 
                                    environment)
        return newProperty
