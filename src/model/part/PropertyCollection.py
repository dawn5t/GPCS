#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 20:11:39 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from .Property import BaseProperty


class ConditionalProperty:
    """
    The class of part properties conditioned on other measures.
    """
    def __init__(self, name: str, 
                 propertyMap: dict[BaseEnvironment, BaseProperty]):
        """
        Initialize a ConditionalProperty object.

        Parameters
        ----------
        name : str
            The name of the property.
        propertyMap : dict[BaseEnvironment, BaseProperty]
            The map of properties to conditions.

        Returns
        -------
        None.
        """
        self.name = name
        self.propertyMap: dict[BaseEnvironment, BaseProperty] = propertyMap
    
    def clone(self) -> 'ConditionalProperty':
        """
        Clone the object.

        Returns
        -------
        ConditionalProperty
            A new ConditionalProperty object.
        """
        return ConditionalProperty(self.name, 
                                   {X.clone(): Y.clone() 
                                    for X, Y in self.propertyMap.items()})

    def getProperty(self, environment: BaseEnvironment = None) -> BaseProperty:
        """
        Get a functional property of a part.        

        Parameters
        ----------
        environment: BaseEnvironment, optional
            The experimental conditions under which the property is determined.
            The default is None, i.e. use the default experimental condition.

        Returns
        -------
        Measure
            The conditional property of the part.
        """
        return self.propertyMap[environment]
    
    def setProperty(self, property: BaseProperty, 
                    environment: BaseEnvironment = None):
        """
        Assign a functional property to a part.

        Parameters
        ----------
        property : BaseProperty
            A functional property to assign to the part.
        environment : BaseEnvironment, optional
            The experimental conditions under which the property is determined.
            The default is None, i.e. use the default experimental condition.

        Returns
        -------
        None.
        """
        if property.name == self.name:
            self.propertyMap[environment] = property
    
    def environments(self) -> list[BaseEnvironment]:
        """
        Get all environments associated with the property.

        Returns
        -------
        list[BaseEnvironment]
            A list of BaseEnvironment objects representing all 
            the experimental conditions involved in the collection.
        """
        return list(self.propertyMap.keys())
    
    def items(self) -> list[tuple[BaseEnvironment, BaseProperty]]:
        """
        Get all properties together with their associated environments.

        Returns
        -------
        list[tuple[BaseEnvironment, BaseProperty]]
            A list of tuples of (BaseEnvironment, BaseProperty) representing 
            all the properties and the corresponding experimental conditions 
            used to characterize them.
        """
        return list(self.propertyMap.items())
