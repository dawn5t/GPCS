#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:38:15 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from contextlib import contextmanager
from .MeasureException import MeasureUnitInconsistentException
from .MeasureUnit import BaseMeasureUnit, CompoundMeasureUnit
from .MeasureValue import MeasureValue, independentDistribution


class BaseMeasure:
    """
    The base class of measures.
    """
    def __init__(self, name: str, value: object = None, 
                 unit: BaseMeasureUnit | str = ''):
        """
        Initialize a BaseMeasure object.

        Parameters
        ----------
        name : str
            The name of the physical quantity.
        value : object, optional
            The unitless part of the corresponding physical quantity, 
            or NoneType if the value is not determined.
            The default is None.
        unit : BaseMeasureUnit or str, optional
            A The unit of the corresponding physical quantity.
            The default is an empty string, i.e. no unit.
        """
        self.name = name
        if isinstance(value, MeasureValue):
            self.value = value
        else:
            self.value = MeasureValue(value)
        if isinstance(unit, BaseMeasureUnit):
            self.unit = unit
        else:
            self.unit = CompoundMeasureUnit.fromString(unit)

    def __eq__(self, other: "BaseMeasure") -> bool:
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
        return hash((self.name, hash(self.value), hash(self.unit)))
    
    def __gt__(self, other: object) -> bool:
        """
        Determine if the measure is greater than another.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is greater than the given object.
        """
        if other == 0:
            return self.value > 0
        if isinstance(other, BaseMeasure):
            if self.unit != other.unit:
                raise MeasureUnitInconsistentException([self.unit, other.unit])
            return self.value > other.value
        if self.unit.similarTo(1):
            return self.value > other
        raise MeasureUnitInconsistentException([str(self.unit), ''])
    
    def __lt__(self, other: object) -> bool:
        """
        Determine if the measure is less than another.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is less than the given object.
        """
        if other == 0:
            return self.value < 0
        if isinstance(other, BaseMeasure):
            if self.unit != other.unit:
                raise MeasureUnitInconsistentException([self.unit, other.unit])
            return self.value < other.value
        if self.unit.similarTo(1):
            return self.value < other
        raise MeasureUnitInconsistentException([self.unit, ''])
    
    def __ge__(self, other: object) -> bool:
        """
        Determine if the measure is greater than or equal to another.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is greater than or equal to the given object.
        """
        if other == 0:
            return self.value >= 0
        if isinstance(other, BaseMeasure):
            if self.unit != other.unit:
                raise MeasureUnitInconsistentException([self.unit, other.unit])
            return self.value >= other.value
        if self.unit.similarTo(1):
            return self.value >= other
        raise MeasureUnitInconsistentException([self.unit, ''])
    
    def __le__(self, other: object) -> bool:
        """
        Determine if the measure is less than or equal to another.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is less than or equal to the given object.
        """
        if other == 0:
            return self.value <= 0
        if isinstance(other, BaseMeasure):
            if self.unit != other.unit:
                raise MeasureUnitInconsistentException([self.unit, other.unit])
            return self.value <= other.value
        if self.unit.similarTo(1):
            return self.value <= other
        raise MeasureUnitInconsistentException([self.unit, ''])
    
    def __abs__(self) -> "BaseMeasure":
        """
        Take the absolute value of the measure.

        Returns
        -------
        BaseMeasure
            A new BaseMeasure object holding the absolute value of 
            the measure.
        """
        return BaseMeasure(self.name, abs(self.value), self.unit)
    
    def __neg__(self) -> "BaseMeasure":
        """
        Perform the negation on the measure value.

        Returns
        -------
        BaseMeasure
            The result of negation.
        """
        return BaseMeasure(self.name, -self.value, self.unit)
    
    def __invert__(self) -> "BaseMeasure":
        """
        Perform the bitwise NOT operation on the measure value.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to perform bitwise NOT with.

        Returns
        -------
        BaseMeasure
            The result of bitwise NOT operation.
        """
        return BaseMeasure(self.name, ~self.value, self.unit)
    
    def __add__(self, other: "BaseMeasure") -> "BaseMeasure":
        """
        Perform the addition on the measure.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to add to the measure.

        Returns
        -------
        BaseMeasure
            The result of addition.
        """
        if other == 0:
            return self
        if self.unit != other.unit:
            raise MeasureUnitInconsistentException([self.unit, other.unit])
        return BaseMeasure(self.name, self.value + other.value, self.unit)
    
    __radd__ = __add__
    
    def __sub__(self, other: "BaseMeasure") -> "BaseMeasure":
        """
        Perform the subtraction on the measure.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to subtract from the measure.

        Returns
        -------
        BaseMeasure
            The result of subtraction.
        """
        if other == 0:
            return self
        if self.unit != other.unit:
            raise MeasureUnitInconsistentException([self.unit, other.unit])
        return BaseMeasure(self.name, self.value - other.value, self.unit)
    
    def __rsub__(self, other: "BaseMeasure") -> "BaseMeasure":
        """
        Perform the reflected subtraction on the measure.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object from which the measure is to be subtracted.

        Returns
        -------
        BaseMeasure
            The result of subtraction.
        """
        return (-self) + other
    
    def __mul__(self, other: object) -> "BaseMeasure":
        """
        Perform the multiplication on the measure.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to multiply with the measure.

        Returns
        -------
        BaseMeasure
            The result of multiplication.
        """
        if isinstance(other, BaseMeasure):
            return BaseMeasure(self.name, self.value * other.value, 
                               CompoundMeasureUnit([self.unit, other.unit]).
                               simplify())
        return BaseMeasure(self.name, self.value * other, self.unit)
    
    __rmul__ = __mul__
    
    def __truediv__(self, other: object) -> "BaseMeasure":
        """
        Perform the true division on the measure.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to divide the measure by.

        Returns
        -------
        BaseMeasure
            The result of true division.
        """
        if isinstance(other, BaseMeasure):
            return BaseMeasure(self.name, self.value / other.value, 
                               CompoundMeasureUnit([self.unit, 1/other.unit]).
                               simplify())
        return BaseMeasure(self.name, self.value / other, self.unit)
    
    def __rtruediv__(self, other: object) -> "BaseMeasure":
        """
        Perform the reversed true division on the measure.

        Parameters
        ----------
        other : object
            A numeric value that the measure shall divide.

        Returns
        -------
        BaseMeasure
            The result of reversed true division.
        """
        return BaseMeasure(self.name, other / self.value, 1 / self.unit)
    
    def __floordiv__(self, other: object) -> "BaseMeasure":
        """
        Perform the floor division on the measure.

        Parameters
        ----------
        other : object
            A BaseMeasure object or numeric value to floor divide 
            the measure by.

        Returns
        -------
        BaseMeasure
            The result of floor division.
        """
        if isinstance(other, BaseMeasure):
            return BaseMeasure(self.name, self.value // other.value, 
                               CompoundMeasureUnit([self.unit, 1/other.unit]).
                               simplify())
        return BaseMeasure(self.name, self.value // other, self.unit)
    
    def __mod__(self, other: object) -> "BaseMeasure":
        """
        Perform the modulo operation on the measure value.

        Parameters
        ----------
        other : object
            A numeric value to compute the modulo with.

        Returns
        -------
        BaseMeasure
            The result of modulo operation.
        """
        return BaseMeasure(self.name, self.value % other, self.unit)
    
    def __pow__(self, other: object) -> "BaseMeasure":
        """
        Perform the power operation on the measure value.

        Parameters
        ----------
        other : object
            A numeric value representing the exponent.

        Returns
        -------
        BaseMeasure
            The result of power operation.
        """
        if other == 0:
            return BaseMeasure(self.name, 1)
        return BaseMeasure(self.name, self.value ** other, self.unit ** other)
    
    def __and__(self, other: "BaseMeasure") -> "BaseMeasure":
        """
        Perform the bitwise AND operation on the measure value.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to perform bitwise AND with.

        Returns
        -------
        BaseMeasure
            The result of bitwise AND operation.
        """
        return BaseMeasure(self.name, self.value & other.value, self.unit)
    
    def __xor__(self, other: "BaseMeasure") -> "BaseMeasure":
        """
        Perform the bitwise XOR operation on the measure value.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to perform bitwise XOR with.

        Returns
        -------
        BaseMeasure
            The result of bitwise XOR operation.
        """
        return BaseMeasure(self.name, self.value ^ other.value, self.unit)
    
    def __or__(self, other: "BaseMeasure") -> "BaseMeasure":
        """
        Perform the bitwise OR operation on the measure value.

        Parameters
        ----------
        other : BaseMeasure
            A BaseMeasure object to perform bitwise OR with.

        Returns
        -------
        BaseMeasure
            The result of bitwise OR operation.
        """
        return BaseMeasure(self.name, self.value | other.value, self.unit)
    
    def __str__(self) -> str:
        """
        Get a string representation of the measure value.

        Returns
        -------
        str
            A string representing the single-point value.
        """
        unitString = str(self.unit)
        return '{}={}'.format(self.name, 
                              self.value if len(unitString) == 0 
                              else '{} {}'.format(self.value, unitString))
    
    def clone(self) -> 'BaseMeasure':
        """
        Clone the object.

        Returns
        -------
        BaseMeasure
            A new BaseMeasure object.
        """
        if self.value == None:
            value = None
        else:
            value = self.value.clone()
        return BaseMeasure(self.name, value, self.unit.clone())

    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BaseMeasure object.

        Parameters
        ----------
        classData : dict
            A dictionary holding the complete data of a measure.

        Returns
        -------
        BaseMeasure
            A BaseMeasure object constructed from the given dictionary.
        """
        if 'value' in classData:
            value = classData['value']
            if type(value) == dict:
                value = MeasureValue.fromDict(value)
        else:
            value = None
        
        if 'unit' in classData:
            unit = CompoundMeasureUnit.fromString(classData['unit'])
        else:
            unit = ''
        
        return ClassType(classData['name'], value, unit)

    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        dict
            A dictionary containing the class data.
        """
        return {'name': self.name, 'unit': str(self.unit), 
                'value': None if self.value is None 
                         else self.value.value if self.value.isSingleValue()
                         else self.value.toDict()}
    
    @contextmanager
    @staticmethod
    def independentDistribution(independent: bool = True):
        """
        Create a context for operating measures with independent distributions 
        of value.

        Parameters
        ----------
        independent : bool, optional
            Whether the distribution of all measure values within the context 
            shall be considered as independent.
            The default is True.

        Returns
        -------
        None.
        """
        token = independentDistribution.set(independent)
        try:
            yield
        finally:
            independentDistribution.reset(token)
    
    def setUnit(self, unit: str):
        """
        Specify the unit for the measure.

        Parameters
        ----------
        unit : str
            A string representing the unit of the physical quantity.

        Returns
        -------
        None.
        """
        self.unit = CompoundMeasureUnit.fromString(unit)
