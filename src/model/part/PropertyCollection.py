#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 20:11:39 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from .Property import BaseProperty


class PropertyList:
    """
    The container class for a collection of unique properties.
    """
    def __init__(self, properties: set[BaseProperty] = None):
        """
        Initialize a PropertyList object.

        Parameters
        ----------
        properties : set[BaseProperty] or NoneType, optional
            A set of BaseProperty objects to include in the collection, 
            or NoneType if no property to include.
            The default is None.

        Returns
        -------
        None.
        """
        if properties is not None:
            self.properties = properties.copy()
        else:
            self.properties = set()
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : PropertyList
            A PropertyList object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.properties == other.properties
    
    def __iter__(self) -> object:
        """
        Get an iterator for the reference items in the list.
        
        Returns
        -------
        object
            An iterator for the references.
        """
        return iter(self.properties)
    
    def __len__(self) -> int:
        """
        Get the number of properties in the collection.

        Returns
        -------
        int
            The total number of properties.
        """
        return len(self.properties)
    
    def clone(self) -> 'PropertyList':
        """
        Clone the object.

        Returns
        -------
        PropertyList
            A new PropertyList object.
        """
        return PropertyList({X.clone() for X in self.properties})
    
    def add(self, property: BaseProperty):
        """
        Add a property to the collection.

        Parameters
        ----------
        property : BaseProperty
            A new property to add to the collection.

        Returns
        -------
        None.
        """
        self.properties.add(property)
    
    def exist(self, name: str) -> bool:
        """
        Determine if a property of given name already exists in the collection

        Parameters
        ----------
        name : str
            The name of the property to check.

        Returns
        -------
        bool
            Whether the specified property exists.
        """
        return any(X.name == name for X in self.properties)
    
    def getByName(self, name: str) -> list[BaseProperty]:
        """
        Get a property in the collection by its name

        Parameters
        ----------
        name : str
            The name of the property to search.

        Returns
        -------
        list[BaseProperty]
            A list of BaseProperty objects of the specified name.
        """
        return [X for X in self.properties if X.name == name]
    
    def update(self, oldProperty: BaseProperty, newProperty: BaseProperty):
        """
        Update a property in the collection.

        Parameters
        ----------
        oldProperty : BaseProperty
            An existing property in the collection.
        newProperty : BaseProperty
            A property to replace the existing property in the collection.

        Returns
        -------
        None.
        """
        try:
            self.properties.remove(oldProperty)
        except KeyError:
            return
        self.properties.add(newProperty)

class ConditionalProperty:
    """
    The class of part properties conditioned on other measures.
    """
    def __init__(self, name: str = '', 
                 propertyMap: dict[BaseEnvironment, PropertyList] = None):
        """
        Initialize a ConditionalProperty object.

        Parameters
        ----------
        name : str, optional
            The name of the property. The default is an empty string.
        propertyMap : dict[BaseEnvironment, BaseProperty] or NoneType, optional
            A dictionary of BaseEnvironment pointing to PropertyList 
            representing the mapping of properties to conditions, or None 
            if no property to include.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.propertyMap = propertyMap or dict()
    
    def __len__(self) -> int:
        """
        Get the number of properties in the collection.

        Returns
        -------
        int
            The total number of properties.
        """
        return len(self.propertyMap)
    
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
    
    def getAll(self) -> PropertyList:
        """
        Get all unique properties regardless of environment.

        Returns
        -------
        PropertyList
            A PropertyList object holding all the properties in the collection.
        """
        return PropertyList(set(Y 
                                for X in self.propertyMap.values() 
                                for Y in X.properties))

    def getProperties(self, environment: BaseEnvironment = None) \
                     -> PropertyList:
        """
        Get a list of properties associated with a specific environment.

        Parameters
        ----------
        environment: BaseEnvironment, optional
            The experimental conditions under which the property is determined.
            The default is None, i.e. use the default experimental condition.

        Returns
        -------
        PropertyList
            A PropertyList object holding the properties associated with 
            the given condition.
        """
        if environment in self.propertyMap:
            return self.propertyMap[environment]
        if environment is None and len(self.propertyMap) > 0:
            return next(iter(self.propertyMap.values()))
        return PropertyList()
    
    def setProperties(self, properties: PropertyList, 
                      environment: BaseEnvironment = None):
        """
        Assign a functional property to a part.

        Parameters
        ----------
        properties : PropertyList
            A list of functional properties to assign to the part.
        environment : BaseEnvironment, optional
            The experimental conditions under which the property is determined.
            The default is None, i.e. use the default experimental condition.

        Returns
        -------
        None.
        """
        self.propertyMap[environment] = properties
    
    def hasEnvironment(self, environment: BaseEnvironment) -> bool:
        """
        Check if an environment is associated with the property.

        Parameters
        ----------
        environment : BaseEnvironment
            A BaseEnvironment object to check.

        Returns
        -------
        bool
            Whether the given environment is associated with the property.
        """
        return environment in self.propertyMap.keys()
    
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
    
    def items(self) -> list[tuple[BaseEnvironment, PropertyList]]:
        """
        Get all properties together with their associated environments.

        Returns
        -------
        list[tuple[BaseEnvironment, PropertyList]]
            A list of tuples of (BaseEnvironment, PropertyList) representing 
            all the properties and the corresponding experimental conditions 
            used to characterize them.
        """
        return list(self.propertyMap.items())
