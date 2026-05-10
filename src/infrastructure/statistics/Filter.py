#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon May  4 20:13:28 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Function import CoefficientOfVariance, Mean


class BaseStatisticalFilter:
    """
    The base class for generic statistical filters.
    """
    def __call__(self, samples: list) -> list:
        """
        Filter a list of samples by specific criteria.

        Parameters
        ----------
        samples : list
            A list of objects representing the samples to filter.

        Returns
        -------
        list
            A list of filtered objects.
        """
        return samples
    
    def filterIndex(self, samples: list) -> list[int]:
        """
        Filter a list of samples by specific criteria and return their indexes.

        Parameters
        ----------
        samples : list
            A list of objects representing the samples to filter.

        Returns
        -------
        list[int]
            A list of integers indicating the index of filtered objects.
        """
        return list(range(0, len(samples)))

class CvFilter(BaseStatisticalFilter):
    """
    The class for filtering numeric values by coefficient of variance (CV).
    """
    def __init__(self, maxCV: float, minSamples: int = 1, 
                 meanThreshold: float = None):
        """
        Initialize a CvFilter function.

        Parameters
        ----------
        maxCV : float
            The maximum coefficient of variance allowed after filtering.
        minSamples : int or NoneType, optional
            The minimum number of samples required after filtering.
            The default is 1.
        meanThreshold : float or NoneType, optional
            The threshold of mean for filtered values below which all filtered 
            values are accepted regardless of their CV, or None if the CV 
            filtering always takes effects.
            The default is None.

        Returns
        -------
        None.
        """
        self.maxCV = maxCV
        self.minSamples = minSamples
        self.meanThreshold = meanThreshold
    
    def __call__(self, samples: list) -> list:
        """
        Overrides BaseStatisticalFilter.__call__().
        """
        return [samples[i] for i in self.filterIndex(samples)]
        
    def filterIndex(self, samples: list) -> list[int]:
        """
        Overrides BaseStatisticalFilter.filterIndex().
        """
        if len(samples) == 0:
            return []
        if len(samples) == 1:
            return [0]
        
        mean = Mean()
        CV = CoefficientOfVariance()
        oldCV = CV(samples)
        
        # Greedily remove samples one at a time
        indexes = list(range(0, len(samples)))
        minSamples = min(self.minSamples, CV.minSampleCount)
        sampleMean = mean(samples)
        while len(indexes) > minSamples and oldCV > self.maxCV:
            if self.meanThreshold is not None and \
               sampleMean < self.meanThreshold:
                break
            
            newCV = [CV([samples[j] for j in indexes if j != i]) 
                     for i in indexes]
            minCV = min(newCV)
            if minCV < oldCV:
                del indexes[newCV.index(minCV)]
                oldCV = minCV
                sampleMean = mean([samples[i] for i in indexes])
            else:
                break
        
        if len(indexes) >= minSamples and \
           (oldCV <= self.maxCV or 
            self.meanThreshold is not None and 
            sampleMean < self.meanThreshold):
            return indexes
        return []
