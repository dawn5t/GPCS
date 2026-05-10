#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec 24 19:55:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .FunctionException import InsufficientSampleCountException


class BaseStatisticalFunction:
    """
    The base class for statistical functions.
    """
    name = ''
    def __init__(self, symbol: str, minSampleCount: int = 0):
        """
        Initialize a BaseStatisticalFunction function.

        Parameters
        ----------
        symbol : str
            The symbol of the function.
        minSampleCount : int, optional
            The minimum number of samples required for calculation.
            The default is 0.

        Returns
        -------
        None.
        """
        self.symbol = symbol
        self.minSampleCount = minSampleCount
    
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
    
    def checkSampleCount(self, samples: list):
        """
        Check if the number of samples satisfies the requried number.

        Parameters
        ----------
        samples : list
            A list of objects representing the samples to check.

        Raises
        ------
        InsufficientSampleCountException
            Raised when the given number of samples does not meet 
            the requirement.

        Returns
        -------
        None.
        """
        if len(samples) < self.minSampleCount:
            raise InsufficientSampleCountException(self.name, 
                                                   self.minSampleCount, 
                                                   len(samples))

class Mean(BaseStatisticalFunction):
    """
    The class for calculating the arithmetic mean.
    """
    name = 'mean'
    def __init__(self, symbol: str = 'mean', minSampleCount: int = 1):
        """
        Overrides BaseStatisticalFunction.__init__().
        """
        super().__init__(symbol, minSampleCount)
    
    def __call__(self, samples: list) -> object:
        """
        Overrides BaseStatisticalFunction.__call__().
        """
        self.checkSampleCount(samples)
        return sum(samples) / len(samples)

class Median(BaseStatisticalFunction):
    """
    The class for calculating the median.
    """
    name = 'median'
    def __init__(self, symbol: str = 'median', minSampleCount: int = 1):
        """
        Overrides BaseStatisticalFunction.__init__().
        """
        super().__init__(symbol, minSampleCount)
    
    def __call__(self, samples: list) -> object:
        """
        Overrides BaseStatisticalFunction.__call__().
        """
        self.checkSampleCount(samples)
        samples = sorted(samples)
        count = len(samples)
        if count % 2 == 1:
            return samples[count // 2]
        else:
            return (samples[count // 2 - 1] + samples[count // 2]) / 2

class CoefficientOfVariance(BaseStatisticalFunction):
    """
    The class for calculating the coefficient of variance (CV).
    """
    name = 'CV'
    def __init__(self, symbol: str = 'CV', minSampleCount: int = 2):
        """
        Overrides BaseStatisticalFunction.__init__().
        """
        super().__init__(symbol, minSampleCount)
    
    def __call__(self, samples: list) -> object:
        """
        Overrides BaseStatisticalFunction.__call__().
        """
        self.checkSampleCount(samples)
        mean = sum(samples) / len(samples)
        stdev = (sum((X - mean) ** 2 for X in samples) / len(samples)) ** 0.5
        return stdev / mean
