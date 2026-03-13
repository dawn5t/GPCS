#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Feb  5 19:38:32 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure
from .PropertyException import \
    PropertyNotDeterminedException, PropertyNameAmbiguousException


class BasePropertyMapper:
    """
    The class for mapping measures to properties.
    """
    def __init__(self, targetProperties: list[str] = None):
        """
        Initialize a BasePropertyMapper object.

        Parameters
        ----------
        targetProperty : str or NoneType, optional
            The name of the target properties to which relevant measures are 
            associated (mapped), or None if all properties shall be mapped.
            The default is None.

        Returns
        -------
        None.
        """
        self.targetProperties = targetProperties
    
    def setTargetProperties(self, targetProperties: list[str]):
        """
        Set the target properties to map.

        Parameters
        ----------
        targetProperties : list[str] or NoneType
            The name of the target properties to which relevant measures are 
            associated (mapped), or None if all properties shall be mapped.

        Returns
        -------
        None.
        """
        self.targetProperties = targetProperties
    
    def nameFromMeasures(self, measures: list[BaseMeasure]) -> str:
        """
        Determine the name of a property from relevant measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
        str
            A property name pertaining to the measures.
        """
        # Strip and lowercase the measure names
        names = self.namesFromMeasures(measures).keys()
        
        # Check if the measure names are unique
        if len(names) == 0:
            raise PropertyNotDeterminedException(0)
        if len(names) > 1:
            raise PropertyNameAmbiguousException(names)
        
        return next(iter(names))
    
    def namesFromMeasures(self, measures: list[BaseMeasure]) -> \
                         dict[str, list[BaseMeasure]]:
        """
        Determine the name of properties from relevant measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
        dict[str, list[BaseMeasure]]
            A dictionary of strings pointing to lists of BaseMeasure objects,
            representing the mapping between measures and the pertaining 
            property names.
        """
        # Strip and lowercase the measure names
        mapping = [(X.name.strip().lower(), X) for X in measures]
        
        # Exclude empty names
        names = set(X[0] for X in mapping if len(X[0]) > 0)
        
        # Include only specific measures
        if self.targetProperties is not None:
            targetProperties = set(X.lower() for X in self.targetProperties)
            names = names.intersection(targetProperties)
        
        return {X: [Y[1] for Y in mapping if Y[0] == X] for X in names}
