#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May 14 19:09:06 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure
from .PropertyCollection import ConditionalProperty


class BasePropertyModel:
    """
    The base class for property model classes.
    """
    def __init__(self, name: str = '', 
                 properties: list[ConditionalProperty] = None, 
                 submodels: list["BasePropertyModel"] = None):
        """
        Initialize a BasePropertyModel object.

        Parameters
        ----------
        name : str, optional
            The name of the model.
            The default is an empty string.
        properties : list[ConditionalProperty] or NoneType, optional
            A list of ConditionalProperty objects holding the properties 
            included by the model, or None if no property.
            The default is None.
        submodels : list[BasePropertyModel] or NoneType, optional
            A list of BasePropertyModel objects representing the component 
            models (submodels) of the model, or NoneType if no submodels.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.properties = properties or list()
        self.submodels = submodels or list()
    
    def getAllProperties(self) -> list[ConditionalProperty]:
        """
        Get all properties included by the model.

        Returns
        -------
        list[ConditionalProperty]
            A list of ConditionalProperty objects holding the properties 
            included by the model.
        """
        properties = self.properties.copy()
        for model in self.submodels:
            properties += model.getAllProperties()
        return properties
    
    def getAllPropertyNames(self) -> list[str]:
        """
        Get the name of all properties included by the model.
        
        Returns
        -------
        list[str]
            A list of strings representing the name of all properties included 
            by the model.
        """
        names = [X.name for X in self.properties]
        for model in self.submodels:
            names += model.getAllPropertyNames()
        return names
    
    def getProperty(self, name: str) -> ConditionalProperty:
        """
        Get a property by its name.
        
        Parameters
        ----------
        name : str
            The name of the property to retrieve.
        
        Returns
        -------
        ConditionalProperty
            A ConditionalProperty object holding the conditional property of 
            the given name.
        """
        for property in self.properties:
            if property.name == name:
                return property
        for model in self.submodels:
            property = model.getProperty(name)
            if property is not None:
                return property
        return ConditionalProperty()
    
    def hasProperty(self, name: str) -> bool:
        """
        Check if a property of specific name is included by the model.

        Parameters
        ----------
        name : str
            The name of the property to check.

        Returns
        -------
        bool
            Whether a property of the given name is included in the model.
        """
        if any(X.name == name for X in self.properties):
            return True
        if any(X.hasProperty(name) for X in self.submodels):
            return True
        return False
    
    def setProperty(self, property: ConditionalProperty):
        """
        Set a property to the model.

        Parameters
        ----------
        property : ConditionalProperty
            A ConditionalProperty object holding the conditional property to 
            be included in the model.

        Returns
        -------
        None.
        """
        for model in self.submodels:
            if model.hasProperty(property.name):
                model.setProperty(property)
                return
        
        for i, oldProperty in enumerate(self.properties):
            if oldProperty.name == property.name:
                self.properties[i] = property
                return
        
        self.properties.append(property)
    
    def generateFromMeasures(self, measures: list[BaseMeasure]) \
                            -> list[ConditionalProperty]:
        """
        Generate a list of conditional properties from a series of measures.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of measured physical quantities.

        Returns
        -------
        list[ConditionalProperty]
            A list of ConditionalProperty objects holding the properties 
            generated from the given measures.
        """
        return []

class StrengthPropertyModel(BasePropertyModel):
    """
    The class for strength property models.
    """
    def __init__(self, name: str = 'strength', 
                 properties: list[ConditionalProperty] = None,
                 submodels: list[BasePropertyModel] = None):
        """
        Initialize a BasePropertyModel object.

        Parameters
        ----------
        name : str, optional
            The name of the model.
            The default is 'strength'.
        properties : list[ConditionalProperty] or NoneType, optional
            A list of ConditionalProperty objects holding the properties 
            included by the model, or None if no property.
            The default is None.
        submodels : list[BasePropertyModel] or NoneType, optional
            A list of BasePropertyModel objects representing the component 
            models (submodels) of the model, or NoneType if no submodels.
            The default is None.

        Returns
        -------
        None.
        """
        if properties is None:
            properties = [ConditionalProperty('strength', dict())]
        super().__init__(name, properties, submodels)
