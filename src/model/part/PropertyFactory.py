#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 14:42:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Function import BaseStatisticalFunction, Mean
from infrastructure.statistics.Filter import BaseStatisticalFilter, CvFilter
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureStatistics import MeasureStatisticalFunction
from .Property import BaseProperty, RelativeProperty
from .PropertyCollection import PropertyList
from .PropertyException import \
    PropertyValueInvalidException, ReferencePropertyUnmatchedException
from .PropertyMapper import BasePropertyMapper
from .PropertyStatistics import PropertyStatisticalFunction


class BasePropertyFactory:
    """
    The base class of factories for BaseProperty.
    """
    def __init__(self, mapper: BasePropertyMapper = None, 
                 measureFilter: BaseStatisticalFilter = None, 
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
        measureFilter : BaseStatisticalFilter or NoneType, optional
            A BaseStatisticalFilter object used to filter measures before 
            calculating the statistic on them, or None if the default filter 
            for the property to create shall be applied.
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
        if measureFilter is None:
            measureFilter = CvFilter(0.3, minSamples = 2)
        self.measureFilter = measureFilter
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
        with BaseMeasure.independentDistribution():
            measure = self.statistic(self.measureFilter(measures))
        
        if backgroundMeasures is not None:
            backgroundMeasures = self.measureFilter(backgroundMeasures)
            with BaseMeasure.independentDistribution():
                background = self.statistic([X for X in backgroundMeasures 
                                             if X.name == measure.name])
            measure -= background
        
        return BaseProperty(self.mapper.nameFromMeasures(measures), measure, 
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
        newProperty.value = property.value * (1 - self.newDataWeight) + \
                            newProperty.value * self.newDataWeight
        
        return newProperty
    
    def createFromProperties(self, properties: list[BaseProperty]) \
                            -> BaseProperty:
        """
        Construct a part property from a list of relevant properties.

        Parameters
        ----------
        properties : list[BaseProperty]
            A list of BaseProperty objects based on which a new property 
            shall be created.

        Returns
        -------
        BaseProperty
            A new property.
        """
        validIndexes = self.measureFilter.filterIndex([X.value 
                                                       for X in properties])
        statistic = PropertyStatisticalFunction(self.statistic)
        return statistic([properties[i] for i in validIndexes])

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
        super().__init__(mapper = baseFactory.mapper, 
                         measureFilter = baseFactory.measureFilter, 
                         newDataWeight = baseFactory.newDataWeight)
        self.baseFactory = baseFactory
        self.referenceProperties = referenceProperties
        self.referencePartID = referencePartID
        self.statistic = baseFactory.statistic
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
        
        referenceMeasure = referenceProperty.value
        if referenceMeasure.value == 0:
            raise PropertyValueInvalidException(referenceProperty.name, 
                                                referenceMeasure)
        
        with BaseMeasure.independentDistribution():
            measure = baseProperty.value / referenceMeasure
            measure.name = propertyName
        if len(self.measureUnit) > 0:
            measure.setUnit(self.measureUnit)
        
        return RelativeProperty(propertyName, measure, self.referencePartID, 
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
        newProperty.referenceID = self.referencePartID
        newProperty.value = property.value * (1 - self.newDataWeight) + \
                            newProperty.value * self.newDataWeight
        if len(self.measureUnit) > 0:
            newProperty.value.setUnit(self.measureUnit)
        
        return newProperty
    
    def createFromProperties(self, properties: list[BaseProperty]) \
                            -> BaseProperty:
        """
        Construct a part property from a list of relevant properties.

        Parameters
        ----------
        properties : list[BaseProperty]
            A list of BaseProperty objects based on which a new property 
            shall be created.

        Returns
        -------
        BaseProperty
            A new property.
        """
        measureName = next(iter(X.value.name for X in properties), '')
        measureFilter = CvFilter(0.3, minSamples = 2, 
                                 meanThreshold = BaseMeasure(measureName, 0.01,
                                                             self.measureUnit))
        validIndexes = measureFilter.filterIndex([X.value for X in properties])
        statistic = PropertyStatisticalFunction(self.statistic)
        return statistic([properties[i] for i in validIndexes])
