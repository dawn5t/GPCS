#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 14:42:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Function import BaseStatisticalFunction, Mean
from model.quantity.Measure import BaseMeasure
from .Property import BaseProperty, RelativeProperty
from .PropertyException import \
    PropertyValueInvalidException, ReferencePropertyUnmatchedException
from .PropertyMapper import BasePropertyMapper


class BasePropertyFactory:
    """
    The base class of factories for BaseProperty.
    """
    def __init__(self, mapper: BasePropertyMapper = None, 
                 calibrationID: int = None, 
                 statistic: BaseStatisticalFunction = None, 
                 newDataWeight: float = 1.0):
        """
        Initialize a BasePropertyFactory object.

        Parameters
        ----------
        mapper : BasePropertyMapper or NoneType, optional
            A BasePropertyMapper object used to map measures to properties, 
            or NoneType if the default mapper shall be used.
            The default is None.
        calibrationID : int or NoneType, optional
            An integer indicating the identity of the calibration to associate   
            with the property, or None if no associated calibration.
            The default is None.
        statistic : BaseStatisticalFunction or NoneType, optional
            A BaseStatisticalFunction object used to calculate a statistic on 
            all measures, or None if the arithmetic mean shall be used.
            The default is None.
        newDataWeight : float, optional
            The weight of new data (**measures**) when updating the existing 
            value of the property; the weight must be greater than 0 and lower 
            than 1.0.
            The default is 1.0, i.e. ignore the existing value completely.

        Returns
        -------
        None.
        """
        self.mapper = mapper or BasePropertyMapper()
        self.calibrationID = calibrationID
        self.statistic = statistic or Mean()
        self.newDataWeight = newDataWeight
    
    def createFromMeasures(self, measures: list[BaseMeasure]) -> BaseProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
        BaseProperty
            A new property.
        """
        propertyName = self.mapper.nameFromMeasures(measures)
        measureName = next((X.name for X in measures if len(X.name) > 0), 
                           propertyName)
        value = self.statistic([X.value for X in measures])
        
        return BaseProperty(propertyName, BaseMeasure(measureName, value), 
                            calibrationID = self.calibrationID)
    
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

        Returns
        -------
        BaseProperty
            An updated property.
        """
        if len(measures) == 0:
            return property
        
        newProperty: BaseProperty = property.clone()
        newProperty.calibrationID = self.calibrationID
        newProperty.value.value = \
            property.value.value * (1 - self.newDataWeight) + \
            self.statistic([X.value for X in measures]) * self.newDataWeight
        
        return newProperty

class RelativePropertyFactory(BasePropertyFactory):
    """
    The factory class for RelativeProperty.
    """
    def __init__(self, referenceProperties: list[BaseProperty], 
                 referencePartID: int, mapper: BasePropertyMapper = None, 
                 calibrationID: int = None, 
                 statistic: BaseStatisticalFunction = None, 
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
        mapper : BasePropertyMapper or NoneType, optional
            A BasePropertyMapper object used to map measures to properties, 
            or NoneType if the default mapper shall be used.
            The default is None.
        calibrationID : int or NoneType, optional
            An integer indicating the identity of the calibration to associate   
            with the property, or None if no associated calibration.
            The default is None.
        statistic : object or NoneType, optional
            A BaseStatisticalFunction object used to calculate a statistic on 
            all measures, or None if the arithmetic mean shall be used.
            The default is None.
        newDataWeight : float, optional
            The weight of new data (**measures**) when updating the existing 
            value of the property; the weight must be greater than 0 and lower 
            than 1.0.
            The default is 1.0, i.e. ignore the existing value completely.

        Returns
        -------
        None.
        """
        super().__init__(mapper, calibrationID, statistic, newDataWeight)
        self.referenceProperties = referenceProperties
        self.referencePartID = referencePartID
    
    def createFromMeasures(self, measures: list[BaseMeasure]) \
                          -> RelativeProperty:
        """
        Overrides BasePropertyFactory.createFromMeasures().
        """
        propertyName = self.mapper.nameFromMeasures(measures)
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
        
        value = self.statistic([X.value for X in measures]) / referenceValue
        
        return RelativeProperty(propertyName, BaseMeasure(measureName, value), 
                                self.referencePartID, 
                                calibrationID = self.calibrationID)
    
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
        
        newProperty: RelativeProperty = property.clone()
        newProperty.calibrationID = self.calibrationID
        newProperty.value.value = \
            property.value.value * (1 - self.newDataWeight) + \
            self.statistic([X.value for X in measures]) / referenceValue * \
            self.newDataWeight
        newProperty.referenceID = self.referencePartID
        
        return newProperty
