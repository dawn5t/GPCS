#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:38:15 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseMeasure:
    """
    The base class of measures.
    """
    def __init__(self, name: str, value: object, unit: str = ''):
        """
        Initialize a BaseMeasure object.

        Parameters
        ----------
        name : str
            The name of the physical quantity.
        value : object
            The value of the corresponding physical quantity.
        unit : str, optional
            The unit of the corresponding physical quantity.
            The default is an empty string, i.e. no unit.
        """
        self.name = name
        self.value = value
        self.unit = unit
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.name == other.name and \
               self.value == other.value and \
               self.unit == other.unit
    
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash((self.name, hash(self.value), self.unit))
    
    def clone(self) -> 'BaseMeasure':
        """
        Clone the object.

        Returns
        -------
        BaseProperty
            A new BaseMeasure object.
        """
        return BaseMeasure(self.name, self.value, self.unit)
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BaseMeasure object.

        Returns
        -------
        BaseMeasure
            A BaseMeasure object constructed from the given dictionary.
        """
        return ClassType(classData['name'], classData.get('value', None), 
                         classData.get('unit', ''))
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'name': self.name, 'value': self.value, 'unit': self.unit}
