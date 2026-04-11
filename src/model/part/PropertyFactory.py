#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 14:42:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Function import BaseStatisticalFunction, Mean
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureStatistics import MeasureStatisticalFunction
from .Property import BaseProperty, RelativeProperty
from .PropertyCollection import PropertyList
from .PropertyException import \
    PropertyValueInvalidException, ReferencePropertyUnmatchedException
from .PropertyMapper import BasePropertyMapper


class BasePropertyFactory:
    """
    The base class of factories for BaseProperty.
    """
    def __init__(self, mapper: BasePropertyMapper = None, 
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
        self.calibrationID = None
        self.mapper = mapper or BasePropertyMapper()
        self.statistic = MeasureStatisticalFunction(statistic or Mean())
        self.newDataWeight = newDataWeight
    
    def setCalibrationID(self, calibrationID: int = None):
        """
        Set the record identity for each calibration.

        Parameters
        ----------
        calibrationID : int
            An integer indicating the identity of the calibration to associate   
            with the property, or None if no associated calibration.
            The default is None.

        Returns
        -------
        None.
        """
        self.calibrationID = calibrationID
    
    def createFromMeasures(self, measures: list[BaseMeasure], 
                           backgroundMeasures: list[BaseMeasure] = None) \
                          -> BaseProperty:
        """
        Construct a part property from a list of measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        backgroundMeasures : list[BaseMeasure] or NoneType, optional
             A list of BaseMeasure objects used as the background (baseline) 
             of the measured physical quantities for calibration, or NoneType 
             if no background shall be considered.

        Returns
        -------
        BaseProperty
            A new property.
        """
        propertyName = self.mapper.nameFromMeasures(measures)
        measureName = next((X.name for X in measures if len(X.name) > 0), 
                           propertyName)
        measureUnit = next((X.unit for X in measures if len(X.unit) > 0), '')
        
        if backgroundMeasures is None:
            background = 0
        else:
            background = self.statistic([X for X in backgroundMeasures 
                                         if X.name == measureName])
        value = self.statistic(measures) - background
        
        return BaseProperty(propertyName, 
                            BaseMeasure(measureName, value, measureUnit), 
                            calibrationID = self.calibrationID)
    
    def updateFromMeasures(self, property: BaseProperty, 
                           measures: list[BaseMeasure], 
                           backgroundMeasures: list[BaseMeasure] = None) \
                          -> BaseProperty:
        """
        Update a part property from a list of measures.

        Parameters
        ----------
        property : BaseProperty
            A part property to update.
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        backgroundMeasures : list[BaseMeasure] or NoneType, optional
             A list of BaseMeasure objects used as the background (baseline) 
             of the measured physical quantities for calibration, or NoneType 
             if no background shall be considered.

        Returns
        -------
        BaseProperty
            An updated property.
        """
        if len(measures) == 0:
            return property
        
        newProperty = self.createFromMeasures(measures, backgroundMeasures)
        newProperty.calibrationID = self.calibrationID
        newProperty.value.value = \
            property.value.value * (1 - self.newDataWeight) + \
            newProperty.value.value * self.newDataWeight
        
        return newProperty

class RelativePropertyFactory(BasePropertyFactory):
    """
    The factory class for RelativeProperty.
    """
    def __init__(self, baseFactory: BasePropertyFactory, 
                 referenceProperties: PropertyList, 
                 referencePartID: int, measureUnit: str = ''):
        """
        Initialize a RelativePropertyFactory object.

        Parameters
        ----------
        baseFactory : BasePropertyFactory
            A BasePropertyFactory object used to create the base properties 
            from which relative properties are calculated.
        referenceProperties : PropertyList
            A PropertyList object holding the properties that serve as 
            the references for the properties to create.
        referencePartID : int
            An integer indicating the identity of the reference part.
        measureUnit : str, optional
            A string representing the measure name for the strength properties 
            to create.
            The default is an empty string, i.e. no unit.

        Returns
        -------
        None.
        """
        super().__init__(baseFactory.mapper, baseFactory.statistic, 
                         baseFactory.newDataWeight)
        self.baseFactory = baseFactory
        self.referenceProperties = referenceProperties
        self.referencePartID = referencePartID
        self.measureUnit = measureUnit
    
    def createFromMeasures(self, measures: list[BaseMeasure], 
                           backgroundMeasures: list[BaseMeasure] = None) \
                          -> RelativeProperty:
        """
        Construct a relative property from a list of measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        backgroundMeasures : list[BaseMeasure] or NoneType, optional
             A list of BaseMeasure objects used as the background (baseline) 
             of the measured physical quantities for calibration, or NoneType 
             if no background shall be considered.

        Returns
        -------
        RelativeProperty
            A new relative property.
        """
        baseProperty = self.baseFactory.createFromMeasures(measures, 
                                                           backgroundMeasures)
        propertyName = baseProperty.name
        measureName = baseProperty.value.name
        referenceProperty = next(iter(X for X in self.referenceProperties 
                                      if X.value.name == measureName), None)
        if referenceProperty is None:
            raise ReferencePropertyUnmatchedException(propertyName,measureName)
        
        referenceValue = referenceProperty.value.value
        if referenceValue == 0:
            raise PropertyValueInvalidException(referenceProperty.name, 
                                                referenceValue)
        
        value = baseProperty.value.value / referenceValue
        return RelativeProperty(propertyName, 
                                BaseMeasure(measureName, value, 
                                            unit = self.measureUnit), 
                                self.referencePartID, 
                                calibrationID = self.baseFactory.calibrationID)
    
    def updateFromMeasures(self, property: RelativeProperty, 
                           measures: list[BaseMeasure], 
                           backgroundMeasures: list[BaseMeasure] = None) \
                          -> RelativeProperty:
        """
        Update a relative property from a list of measures.

        Parameters
        ----------
        property : RelativeProperty
            A relative property to update.
        measures : list[BaseMeasure]
            A list of measured physical quantities.
        backgroundMeasures : list[BaseMeasure] or NoneType, optional
             A list of BaseMeasure objects used as the background (baseline) 
             of the measured physical quantities for calibration, or NoneType 
             if no background shall be considered.

        Returns
        -------
        RelativeProperty
            An updated relative property.
        """
        if len(measures) == 0:
            return property
        
        newProperty = self.createFromMeasures(measures, backgroundMeasures)
        newProperty.calibrationID = self.baseFactory.calibrationID
        newProperty.value.value = \
            property.value.value * (1 - self.newDataWeight) + \
            newProperty.value.value * self.newDataWeight
        newProperty.referenceID = self.referencePartID
        
        return newProperty
