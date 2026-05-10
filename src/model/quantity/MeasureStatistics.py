#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Mar 10 20:46:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Distribution import DiscreteDistribution
from infrastructure.statistics.Function import BaseStatisticalFunction
from .Measure import BaseMeasure
from .MeasureValue import MeasureValue
from .MeasureException import MeasureUnitInconsistentException


class MeasureStatisticalFunction:
    """
    The class for statistical functions for measures.
    """
    def __init__(self, statistic: BaseStatisticalFunction):
        """
        Initialize a MeasureStatisticalFunction object.

        Parameters
        ----------
        statistic : BaseStatisticalFunction
            A BaseStatisticalFunction object used to calculate statistics on 
            measures.

        Returns
        -------
        None.
        """
        self.statistic = statistic
    
    def __call__(self, samples: list[BaseMeasure]) -> BaseMeasure:
        """
        Calculate the statistic on a list of samples.

        Parameters
        ----------
        samples : list[BaseMeasure]
            A list of BaseMeasure object representing the samples on which 
            the statistic shall be obtained.

        Returns
        -------
        BaseMeasure
            A BaseMeasure object holding the statistic calculated on the given 
            measures.
        """
        units = set(X.unit for X in samples)
        if len(units) > 1:
            raise MeasureUnitInconsistentException(sorted(units, 
                                                          key=lambda X:X.name))
        
        values = [X.value.value for X in samples]
        return BaseMeasure(next(iter(X.name for X in samples 
                                     if len(X.name) > 0), ''), 
                           MeasureValue(self.statistic(values), 
                                        DiscreteDistribution(values)), 
                           next(iter(units), ''))
