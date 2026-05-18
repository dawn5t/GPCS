#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  9 12:14:47 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Filter import BaseStatisticalFilter
from infrastructure.statistics.Function import BaseStatisticalFunction
from model.quantity.Measure import BaseMeasure
from .Property import BaseProperty
from .PropertyCollection import PropertyList
from .PropertyFactory import BasePropertyFactory, RelativePropertyFactory
from .DerivedPropertyMapper import StrengthMapper
from .PropertyException import PropertyNormalizationInvalidException


class BaseStrengthFactory(BasePropertyFactory):
    """
    The base class for factories of strength properties.
    """
    def __init__(self, mapper: StrengthMapper = None, 
                 measureFilter: BaseStatisticalFilter = None, 
                 statistic: BaseStatisticalFunction = None, 
                 newDataWeight: float = 1.0):
        """
        Initialize a BaseStrengthFactory object.

        Parameters
        ----------
        mapper : StrengthMapper or NoneType, optional
            A StrengthMapper object used to map measures to strengths, 
            or NoneType if the default mapper shall be used.
            The default is None.
        measureFilter : BaseStatisticalFilter or NoneType, optional
            A BaseStatisticalFilter object used to filter measures before 
            calculating the statistic on them, or None if no filter to apply.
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
        if mapper is None:
            mapper = StrengthMapper()
        super().__init__(mapper = mapper, measureFilter = measureFilter, 
                         statistic = statistic, newDataWeight = newDataWeight)
    
    def createFromMeasures(self, measures: list[BaseMeasure], 
                           backgroundMeasures: list[BaseMeasure] = None) \
                          -> BaseProperty:
        """
        Overrides BasePropertyFactory.createFromMeasures().
        """
        propertyName = self.mapper.nameFromMeasures(measures)
        strengthMeasureName = self.mapper.strengthMeasureName()
        strengthMeasures = \
            self.measureFilter(self.mapper.filterStrengthMeasures(measures))
        
        normalizingMeasures = \
            self.measureFilter(self.mapper.filterNormalizingMeasures(measures))
        if len(normalizingMeasures) > 0:
            with BaseMeasure.independentDistribution():
                normalizingFactor = self.statistic(normalizingMeasures)
        else:
            normalizingFactor = 1
        if normalizingFactor <= 0:
            raise PropertyNormalizationInvalidException(propertyName, 
                                                        normalizingFactor)
        
        if backgroundMeasures is None:
            background = 0
        else:
            backgroundMeasures = [X for X in backgroundMeasures 
                                  if X.name == strengthMeasureName]
            with BaseMeasure.independentDistribution():
                background = \
                    self.statistic(self.measureFilter(backgroundMeasures))
        
        with BaseMeasure.independentDistribution():
            measure = self.statistic([X - background 
                                      for X in strengthMeasures])
        if normalizingFactor != 1:
            measure /= normalizingFactor
            measure.name = propertyName
        
        return BaseProperty(propertyName, measure, 
                            calibrationID = self.calibrationID) 

class RelativeStrengthFactory(RelativePropertyFactory):
    """
    The factory class for relative strength properties.
    """
    def __init__(self, baseFactory: BaseStrengthFactory, 
                 referenceProperties: PropertyList, 
                 referencePartID: int, measureUnit: str = ''):
        """
        Initialize a RelativeStrengthFactory object.

        Parameters
        ----------
        baseFactory : BaseStrengthFactory
            A BaseStrengthFactory object used to create the base strengths 
            from which relative strengths are calculated.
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
        super().__init__(baseFactory, referenceProperties, referencePartID, 
                         measureUnit = measureUnit)

class RelativePromoterStrengthFactory(RelativeStrengthFactory):
    """
    The factory class for relative strength in a promoter functionality.
    """
    def __init__(self, baseFactory: BaseStrengthFactory, 
                 referenceProperties: PropertyList, 
                 referencePartID: int):
        """
        Overrides RelativeStrengthFactory.__init__().
        """
        super().__init__(baseFactory, referenceProperties, referencePartID, 
                         measureUnit = 'RPU')

class RelativeRbsStrengthFactory(RelativeStrengthFactory):
    """
    The factory class for relative strength in an RBS functionality.
    """
    def __init__(self, baseFactory: BaseStrengthFactory, 
                 referenceProperties: PropertyList, 
                 referencePartID: int):
        """
        Overrides RelativeStrengthFactory.__init__().
        """
        super().__init__(baseFactory, referenceProperties, referencePartID, 
                         measureUnit = 'RRU')

class RelativeTerminatorStrengthFactory(RelativeStrengthFactory):
    """
    The factory class for relative strength in a terminal functionality.
    """
    def __init__(self, baseFactory: BaseStrengthFactory, 
                 referenceProperties: PropertyList, 
                 referencePartID: int):
        """
        Overrides RelativeStrengthFactory.__init__().
        """
        super().__init__(baseFactory, referenceProperties, referencePartID, 
                         measureUnit = 'RTS')
