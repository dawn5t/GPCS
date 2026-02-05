#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec 24 20:50:56 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Measurement import BaseMeasurement
from model.part.PropertyMapper import BasePropertyMapper


class BaseSampler:
    """
    The base class for selecting samples.
    """
    def group(self, samples: list) -> dict[str, list]:
        """
        Organize samples into groups.

        Parameters
        ----------
        samples : list
            A list of objects representing the samples to group.

        Returns
        -------
        dict[str, list]
            A dictionary of strings pointing to lists of objects reprenting 
            the groupped samples and their identities.
            The length of the dictionary equals to the number of groups, and 
            the length of the list equals to the size of each group.
        """
        return {str(i): [X] for i, X in enumerate(samples)}

class BaseMeasurementSampler(BaseSampler):
    """
    The base class for selecting measurements.
    """
    def __init__(self, propertyMapper: BasePropertyMapper = None):
        """
        Initialize a BaseMeasurementSampler object.

        Parameters
        ----------
        propertyMapper : BasePropertyMapper or NoneType, optional
            A BasePropertyMapper object used to map measures to the relevant 
            property names, or None if the default property mapper shall 
            be used.
            The default is None.

        Returns
        -------
        None.
        """
        self.propertyMapper = propertyMapper or BasePropertyMapper()
    
    def group(self, samples: list[BaseMeasurement]) \
             -> dict[str, list[BaseMeasurement]]:
        """
        Overrides BaseSampler.group().
        """
        propertyMap = self.propertyMapper.namesFromMeasures([X.result 
                                                             for X in samples])
        return {X: [Z for Z in samples if Z.result in Y] 
                for X, Y in propertyMap.items()}
