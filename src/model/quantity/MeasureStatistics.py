#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Mar 10 20:46:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.statistics.Function import BaseStatisticalFunction
from .Measure import BaseMeasure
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
    
    def __call__(self, samples: list[BaseMeasure]) -> object:
        """
        Calculate the statistic on a list of samples.

        Parameters
        ----------
        samples : list[BaseMeasure]
            A list of BaseMeasure object representing the samples on which 
            the statistic shall be obtained.

        Returns
        -------
        object
            A statistic calculated on the given measures.
        """
        units = set(X.unit for X in samples)
        if len(units) > 1:
            raise MeasureUnitInconsistentException(sorted(units))
        return self.statistic([X.value for X in samples])
