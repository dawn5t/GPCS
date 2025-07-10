#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 20:11:39 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure
from .Property import BaseProperty


class ConditionalProperty:
    """
    The class of part properties conditioned on other measures.
    """
    def __init__(self, name: str, 
                 propertyMap: dict[set[BaseMeasure], BaseProperty]):
        """
        Initialize a ConditionalProperty object.

        Parameters
        ----------
        name : str
            The name of the property.
        propertyMap : dict[set[BaseMeasure], BaseProperty]
            The map of properties to conditions.

        Returns
        -------
        None.
        """
        self.name = name
        self.propertyMap: dict[set[BaseMeasure], BaseMeasure] = propertyMap
    
    def getProperty(self, conditions: set[BaseMeasure] = None) -> BaseMeasure:
        """
        Get a functional property of a part.        

        Parameters
        ----------
        conditions : set[Measure], optional
            The experimental conditions under which the property is determined.
            The default is None, i.e. use the default experimental condition.

        Returns
        -------
        Measure
            The conditional property of the part.
        """
        return self.propertyMap[conditions]
    
    def setProperty(self, property: BaseMeasure, 
                    conditions: set[BaseMeasure] = None):
        """
        Assign a functional property to a part.

        Parameters
        ----------
        property : BaseMeasure
            A functional property to assign to the part.
        conditions : set[BaseMeasure], optional
            The experimental conditions under which the property is determined.
            The default is None, i.e. use the default experimental condition.

        Returns
        -------
        None.
        """
        if property.name == self.name:
            self.propertyMap[conditions] = property
