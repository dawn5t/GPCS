#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 17:24:38 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure


class BaseEnvironment:
    """
    The base class of combinations of environmental conditions.
    """
    def __init__(self, conditions: set[BaseMeasure] = None, 
                 name: str = ''):
        """
        Initialize a BaseEnvironment object.

        Parameters
        ----------
        conditions : set[BaseMeasure], optional
            The environmental conditions characterized by a set of physical 
            quantities.
            The default is None, i.e. no known conditions.
        name : str, optional
            The name of the environment. The default is an empty string.

        Returns
        -------
        None.
        """
        self.conditions = conditions or set()
        self.name = name
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseEnvironment
            A BaseEnvironment object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               len(self.conditions) == len(other.conditions) and \
               all(X in other.conditions for X in self.conditions)
    
    def __getitem__(self, key: str) -> BaseMeasure:
        """
        Get an environmental condition by its name.

        Parameters
        ----------
        key : str
            The name of an environmental condition.

        Returns
        -------
        BaseMeasure
            The corresponding physical quantity.
        """
        value = next(iter((X for X in self.conditions if X.name == key)), None)
        if value is None:
            raise ValueError('condition "{}" not found'.format(key))
        return value
    
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash(tuple(sorted(hash(X) for X in self.conditions)))
    
    def __iter__(self) -> object:
        """
        Get an iterator for the environmental conditions.
        
        Returns
        -------
        object
            An iterator for the environmental conditions.
        """
        return iter(self.conditions)
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BaseEnvironment object.

        Returns
        -------
        BaseMeasure
            A BaseEnvironment object constructed from the given dictionary.
        """
        return ClassType({BaseMeasure.fromDict(X) 
                          for X in classData.get('conditions', [])}, 
                         name = classData.get('name', None))
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'name': self.name, 
                'conditions': [X.toDict() 
                               for X in sorted(self.conditions, 
                                               key = lambda Y: Y.name)]}
    
    def clone(self) -> 'BaseEnvironment':
        """
        Clone the object.

        Returns
        -------
        BaseEnvironment
            A new BaseEnvironment object.
        """
        return BaseEnvironment({X.clone() for X in self.conditions}, self.name)
    
    def conditionNames(self) -> list[str]:
        """
        Get the name of associated environmental conditions.

        Returns
        -------
        list[str]
            The name of all environmental conditions.
        """
        return sorted(set(X.name for X in self.conditions))
    
    def getCondition(self, name: str, default: object = None) -> BaseMeasure:
        """
        Get an environmental condition by its name.

        Parameters
        ----------
        name : str
            The name of an environmental condition.
        default : object, optional
            The default value to return when the specified condition does not 
            exist. 
            The default is None.

        Returns
        -------
        BaseMeasure
            The corresponding physical quantity, or type(default) if 
            no condition of given name can be found.
        """
        return next(iter((X for X in self.conditions if X.name == name)), 
                    default)
    
    def hasCondition(self, name: str) -> bool:
        """
        Check if the environment includes a condition of specific name.
        
        Parameters
        ----------
        name : str
            The name of an environmental condition to search.

        Returns
        -------
        bool
            Whether the current environment includes a condition of given name.
        """
        return any(X.name == name for X in self.conditions)
    
    def includes(self, other: "BaseEnvironment") -> bool:
        """
        Determine if the current environment includes all conditions from 
        another environment.

        Parameters
        ----------
        other : BaseEnvironment
            A BaseEnvironment object to compare with.

        Returns
        -------
        bool
            Whether the current environment includes all conditions of 
            the other environment.
        """
        return all(X in self.conditions for X in other.conditions)
    
    def intersection(self, other: "BaseEnvironment") -> "BaseEnvironment":
        """
        Calculate the intersection with another environment.

        Parameters
        ----------
        other : BaseEnvironment
            A BaseEnvironment object to intersects with.

        Returns
        -------
        BaseEnvironment
            A new BaseEnvironment object containing only the environmental 
            conditions that are present in both environments.
        """
        return BaseEnvironment({X for X in self.conditions 
                                if X in other.conditions})
    
    def removeCondition(self, conditionName: str) -> "BaseEnvironment":
        """
        Remove an environmental condition from the environment.

        Parameters
        ----------
        conditionName : str
            The name of the environmental condition to remove.

        Returns
        -------
        BaseEnvironment
            A new BaseEnvironment object without the specified condition.
            If the condition does not exist, returns the current environment 
            unchanged.
        """
        if any(X.name == conditionName for X in self.conditions):
            return BaseEnvironment({X for X in self.conditions 
                                    if X.name != conditionName}, self.name)
        return self
    
    def update(self, newEnvironment: "BaseEnvironment", 
               overwrite: bool = True) -> "BaseEnvironment":
        """
        Update the current environment with another environment.

        Parameters
        ----------
        newEnvironment : BaseEnvironment
            A BaseEnvironment object holding the environmental conditions to 
            include in the current environment.
        overwrite : bool, optional
            Whether to overwrite existing environmental conditions with 
            the same name.
            The default is True.

        Returns
        -------
        BaseEnvironment
            A new BaseEnvironment object with updated environmental conditions.
        """
        conditions = self.conditions.copy()
        conditionNames = set(X.name for X in conditions)
        for newCondition in newEnvironment:
            if newCondition.name in conditionNames:
                if not overwrite:
                    continue
                conditions.remove(self[newCondition.name])
            conditions.add(newCondition)
        return BaseEnvironment(conditions, self.name)
