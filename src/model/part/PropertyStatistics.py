#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Mar 10 21:10:23 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.FunctionException import \
    InsufficientSampleCountException
from model.quantity.MeasureStatistics import MeasureStatisticalFunction
from .Property import BaseProperty
from .PropertyException import PropertyInsufficientForStatisticException


class PropertyStatisticalFunction:
    """
    The class for statistical functions for measures.
    """
    def __init__(self, statistic: MeasureStatisticalFunction):
        """
        Initialize a PropertyStatisticalFunction object.

        Parameters
        ----------
        statistic : MeasureStatisticalFunction
            A MeasureStatisticalFunction object used to calculate statistics 
            on properties.

        Returns
        -------
        None.
        """
        self.statistic = statistic
    
    def __call__(self, samples: list[BaseProperty]) -> BaseProperty:
        """
        Calculate the statistic on a list of properties.

        Parameters
        ----------
        samples : list[BaseProperty]
            A list of BaseProperty object representing the properties on which 
            the statistic shall be obtained.

        Returns
        -------
        BaseProperty
            A BaseProperty holding a measure with statistic calculated on 
            the given properties.
        """
        try:
            measure = self.statistic([X.value for X in samples])
        except InsufficientSampleCountException as e:
            raise PropertyInsufficientForStatisticException(e.functionName, 
                                                            len(samples))
        newProperty = samples[0].clone()
        newProperty.value = measure
        return newProperty
