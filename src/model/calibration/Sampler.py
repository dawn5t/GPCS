#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec 24 20:50:56 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.MeasurementSampler import BaseMeasurementSampler
from model.experiment.Measurement import BaseMeasurement
from model.part.PropertyMapper import BasePropertyMapper


class PropertySampler(BaseMeasurementSampler):
    """
    A sampler that groups measurements by their environment conditions.
    """
    def __init__(self, propertyMapper: BasePropertyMapper | None = None):
        """
        Initialize a PropertySampler object.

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
    
    def groupByProperty(self, samples: list[BaseMeasurement]) \
                       -> dict[str, list[BaseMeasurement]]:
        """
        Organize measurements into groups by relevant properties.

        Parameters
        ----------
        samples : list
            A list of BaseMeasurement objects representing the measurements 
            to group.

        Returns
        -------
        dict[str, list[BaseMeasurement]]
            A dictionary of strings pointing to lists of BaseMeasurement 
            objects reprenting the name of relevant properties and 
            the corresponding measurements. The length of the dictionary 
            equals to the number of groups, and the length of the list equals 
            to the size of each group.
        """
        propertyMap = self.propertyMapper.namesFromMeasures([X.result 
                                                             for X in samples])
        return {X: [Z for Z in samples if Z.result in Y] 
                for X, Y in propertyMap.items()}
