#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 14:42:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import statistics
from .Property import BaseMeasure, BaseProperty
from .PropertyException import \
    PropertyNotDeterminedException, PropertyNameAmbiguousException


class BasePropertyFactory:
    """
    The base class of factories for BaseProperty.
    """
    def __init__(self):
        """
        Initialize a BasePropertyFactory object.

        Returns
        -------
        None.
        """
        pass
    
    @staticmethod
    def nameFromMeasures(measures: list[BaseMeasure]) -> str:
        """
        Determine the name of a property from relevant measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
        str
            A property name pertaining to the measures.
        """
        names = BasePropertyFactory.namesFromMeasures(measures)
        
        # Check if the measure names are unique
        if len(names) == 0:
            raise PropertyNotDeterminedException(0)
        if len(names) > 1:
            raise PropertyNameAmbiguousException(names)
        
        return next(iter(names))
    
    @staticmethod
    def namesFromMeasures(measures: list[BaseMeasure]) -> set[str]:
        """
        Determine the name of properties from relevant measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
        set[str]
            A set of property names pertaining to the measures.
        """
        # Strip and lowercase the measure names
        names = set(X.name.strip().lower() for X in measures)
        
        # Exclude empty names
        return set(X for X in names if len(X) > 0)
    
    @staticmethod
    def selectStatisticByName(name: str) -> object:
        """
        Select a statistical function by name.

        Parameters
        ----------
        name : str
            The name of a statistical function.

        Returns
        -------
        object
            A callable object for transforming numeric values.
        """
        if name == 'median':
            return statistics.median
        return statistics.mean
    
    def createFromMeasures(self, measures: list[BaseMeasure], 
                           statistics: str = 'mean') -> BaseProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        statistics : str, optional
            A statistical function, either 'mean' or 'median', to convert 
            multiple instances of a physical quantity into a single instance.
            The default is 'mean'.

        Returns
        -------
        BaseProperty
            A new property.
        """
        propertyName = self.nameFromMeasures(measures)
        measureName = next((X.name for X in measures if len(X.name) > 0), 
                           propertyName)
        statisticalFunction = self.selectStatisticByName(statistics)
        value = statisticalFunction(X.value for X in measures)
        return BaseProperty(propertyName, BaseMeasure(measureName, value))
    
    def updateFromMeasures(self, property: BaseProperty, 
                           measures: list[BaseMeasure], 
                           statistics: str = 'mean', 
                           newDataWeight: float = 1.0) -> BaseProperty:
        """
        Update a part property from a list of measures.

        Parameters
        ----------
        property : BaseProperty
            A part property to update.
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
        BaseProperty
            An updated property.
        """
        if len(measures) == 0:
            return property
        
        statisticalFunction = self.selectStatisticByName(statistics)
        newValue = statisticalFunction(X.value for X in measures)
        newProperty: BaseProperty = property.clone()
        newProperty.value.value = property.value.value * (1 - newDataWeight) +\
                                  newValue * newDataWeight
        return newProperty
