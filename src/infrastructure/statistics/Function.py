#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec 24 19:55:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import statistics


class BaseStatisticalFunction:
    """
    The base class for statistical functions.
    """
    name = ''
    def __init__(self, symbol: str):
        """
        Initialize a BaseStatisticalFunction function.

        Parameters
        ----------
        symbol : str
            The symbol of the function.

        Returns
        -------
        None.
        """
        self.symbol = symbol
    
    def __call__(self, samples: list) -> object:
        """
        Calculate the statistic on a list of samples.

        Parameters
        ----------
        samples : list
            A list of objects representing the samples on which the statistic 
            shall be obtained.

        Returns
        -------
        object
            The calculated value of the statistic.
        """
        raise NotImplementedError(BaseStatisticalFunction.__call__)

class Mean(BaseStatisticalFunction):
    """
    The class for calculating the arithmetic mean.
    """
    name = 'mean'
    def __init__(self, symbol: str = 'mean'):
        """
        Overrides BaseStatisticalFunction.__init__().
        """
        super().__init__(symbol)
    
    def __call__(self, samples: list) -> object:
        """
        Overrides BaseStatisticalFunction.__call__().
        """
        return statistics.mean(samples)

class Median(BaseStatisticalFunction):
    """
    The class for calculating the median.
    """
    name = 'median'
    def __init__(self, symbol: str = 'median'):
        """
        Overrides BaseStatisticalFunction.__init__().
        """
        super().__init__(symbol)
    
    def __call__(self, samples: list) -> object:
        """
        Overrides BaseStatisticalFunction.__call__().
        """
        return statistics.median(samples)
