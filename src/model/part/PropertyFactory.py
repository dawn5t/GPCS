#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 14:42:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import statistics
from .Property import BaseMeasure, BaseProperty, RelativeProperty
from .PropertyException import \
    PropertyNotDeterminedException, PropertyNameAmbiguousException, \
    PropertyValueInvalidException, ReferencePropertyUnmatchedException


class BasePropertyFactory:
    """
    The base class of factories for BaseProperty.
    """
    def __init__(self, statistics: str = 'mean', newDataWeight: float = 1.0):
        """
        Initialize a BasePropertyFactory object.

        Parameters
        ----------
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
        None.
        """
        self.statistics = statistics
        self.newDataWeight = newDataWeight
    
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
        # Strip and lowercase the measure names
        names = BasePropertyFactory.namesFromMeasures(measures).keys()
        
        # Check if the measure names are unique
        if len(names) == 0:
            raise PropertyNotDeterminedException(0)
        if len(names) > 1:
            raise PropertyNameAmbiguousException(names)
        
        return next(iter(names))
    
    @staticmethod
    def namesFromMeasures(measures: list[BaseMeasure]) -> \
                         dict[str, list[BaseMeasure]]:
        """
        Determine the name of properties from relevant measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
       dict[str, list[BaseMeasure]]
            A dictionary of strings pointing to lists of BaseMeasure objects,
            representing the mapping between measures and the pertaining 
            property names.
        """
        
        # Strip and lowercase the measure names
        mapping = [(X.name.strip().lower(), X) for X in measures]
        
        # Exclude empty names
        names = set(X[0] for X in mapping if len(X[0]) > 0)
        
        return {X: [Y[1] for Y in mapping if Y[0] == X] for X in names}
    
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
    
    def createFromMeasures(self, measures: list[BaseMeasure]) -> BaseProperty:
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
        statisticalFunction = self.selectStatisticByName(self.statistics)
        value = statisticalFunction(X.value for X in measures)
        
        return BaseProperty(propertyName, BaseMeasure(measureName, value))
    
    def updateFromMeasures(self, property: BaseProperty, 
                           measures: list[BaseMeasure]) -> BaseProperty:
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

        Returns
        -------
        BaseProperty
            An updated property.
        """
        if len(measures) == 0:
            return property
        
        statisticalFunction = self.selectStatisticByName(self.statistics)
        newValue = statisticalFunction(X.value for X in measures)
        
        newProperty: BaseProperty = property.clone()
        newProperty.value.value = \
            property.value.value * (1 - self.newDataWeight) + \
            newValue * self.newDataWeight
        
        return newProperty

class RelativePropertyFactory(BasePropertyFactory):
    """
    The factory class for RelativeProperty.
    """
    def __init__(self, referenceProperties: list[BaseProperty], 
                 referencePartID: int, statistics: str = 'mean', 
                 newDataWeight: float = 1.0):
        """
        Initialize a RelativePropertyFactory object.

        Parameters
        ----------
        referenceProperties : list[BaseProperty]
            A list of properties serving as the references for the properties 
            to create.
        referencePartID : int
            An integer indicating the identity of the reference part.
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
        None.
        """
        super().__init__(statistics, newDataWeight)
        self.referenceProperties = referenceProperties
        self.referencePartID = referencePartID
    
    def createFromMeasures(self, measures: list[BaseMeasure]) \
                          -> RelativeProperty:
        """
        Overrides BasePropertyFactory.createFromMeasures().
        """
        propertyName = self.nameFromMeasures(measures)
        measureName = next((X.name for X in measures if len(X.name) > 0), 
                           propertyName)
        referenceProperty = next(iter(X for X in self.referenceProperties 
                                      if X.value.name == measureName), None)
        if referenceProperty is None:
            raise ReferencePropertyUnmatchedException(propertyName,measureName)
        
        referenceValue = referenceProperty.value.value
        if referenceValue == 0:
            raise PropertyValueInvalidException(self.referenceProperty.name, 
                                                referenceValue)
        
        statisticalFunction = self.selectStatisticByName(self.statistics)
        value = statisticalFunction(X.value for X in measures) / referenceValue
        
        return RelativeProperty(propertyName, BaseMeasure(measureName, value), 
                                self.referencePartID)
    
    def updateFromMeasures(self, property: BaseProperty, 
                           measures: list[BaseMeasure]) -> RelativeProperty:
        """
        Overrides BasePropertyFactory.updateFromMeasures().
        """
        if len(measures) == 0:
            return property
        
        measureName = property.value.name
        referenceProperty = next(iter(X for X in self.referenceProperties 
                                      if X.value.name == measureName), None)
        if referenceProperty is None:
            raise ReferencePropertyUnmatchedException(property.name, 
                                                      measureName)
        
        referenceValue = referenceProperty.value.value
        if referenceValue == 0:
            raise PropertyValueInvalidException(self.referenceProperty.name, 
                                                referenceValue)
        
        statisticalFunction = self.selectStatisticByName(self.statistics)
        newValue = statisticalFunction(X.value for X in measures)
        
        newProperty: RelativeProperty = property.clone()
        newProperty.value.value = \
            (property.value.value * (1 - self.newDataWeight) + 
             newValue * self.newDataWeight) / referenceValue
        newProperty.referenceID = self.referencePartID
        
        return newProperty
