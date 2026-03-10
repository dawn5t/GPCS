#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  9 12:14:47 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Function import BaseStatisticalFunction
from model.quantity.Measure import BaseMeasure
from .Property import BaseProperty
from .PropertyFactory import BasePropertyFactory, RelativePropertyFactory
from .DerivedPropertyMapper import StrengthMapper
from .PropertyException import PropertyNormalizationInvalidException


class BaseStrengthFactory(BasePropertyFactory):
    """
    The base class for factories of strength properties.
    """
    def __init__(self, mapper: StrengthMapper = None, 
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
        super().__init__(mapper, statistic = statistic, 
                         newDataWeight = newDataWeight)
    
    def createFromMeasures(self, measures: list[BaseMeasure]) -> BaseProperty:
        """
        Overrides BasePropertyFactory.createFromMeasures().
        """
        propertyName = self.mapper.nameFromMeasures(measures)
        strengthMeasures = self.mapper.filterStrengthMeasures(measures)
        normalizingMeasures = self.mapper.filterNormalizingMeasures(measures)
        normalizingFactor = self.statistic([X.value 
                                            for X in normalizingMeasures])
        if normalizingFactor <= 0:
            raise PropertyNormalizationInvalidException(propertyName, 
                                                        normalizingFactor)
        
        value = self.statistic([X.value for X in strengthMeasures]) / \
                normalizingFactor
        return BaseProperty(propertyName, BaseMeasure(propertyName, value), 
                            calibrationID = self.calibrationID) 
    
class RelativeStrengthFactory(RelativePropertyFactory):
    """
    The factory class for relative strength properties.
    """
    def __init__(self, baseFactory: BaseStrengthFactory, 
                 referenceProperties: list[BaseProperty], 
                 referencePartID: int):
        """
        Initialize a RelativeStrengthFactory object.

        Parameters
        ----------
        referenceProperties : list[BaseProperty]
            A list of properties serving as the references for the properties 
            to create.
        referencePartID : int
            An integer indicating the identity of the reference part.
        baseFactory : BaseStrengthFactory or NoneType, optional
            A BaseStrengthFactory object used to create the base strengths 
            from which relative strengths are calculated.

        Returns
        -------
        None.
        """
        super().__init__(baseFactory, referenceProperties, referencePartID)
