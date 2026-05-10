#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr 13 17:42:55 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from contextvars import ContextVar  
from infrastructure.statistics.Distribution import DiscreteDistribution


independentDistribution = \
    ContextVar('MeasureValue.distribution.independent', default = False)

class MeasureValue:
    """
    The container class for the unitless part of a value of measurement.
    """
    def __init__(self, value: object, distribution: DiscreteDistribution=None):
        """
        Initialize a MeasureValue object.

        Parameters
        ----------
        value : object, optional
            The single value (point estimate) of a phyiscal quantity.
        distribution : DiscreteDistribution or NoneType, optional
            A DiscreteDistribution object representing the distribution of 
            the value of a phyiscal quantity.
            The default is None.
        """
        self.value = value
        self.distribution = distribution
    
    def __eq__(self, other: "MeasureValue") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.value == other.value and \
               self.distribution == other.distribution or \
               self.value == other
   
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash((hash(self.value), hash(self.distribution)))
    
    def __gt__(self, other: object) -> bool:
        """
        Determine if the measure value is greater than another.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is greater than the given object.
        """
        if isinstance(other, MeasureValue):
            other = other.value
        return self.value > other
    
    def __lt__(self, other: object) -> bool:
        """
        Determine if the measure value is less than another.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is less than the given object.
        """
        if isinstance(other, MeasureValue):
            other = other.value
        return self.value < other
    
    def __ge__(self, other: object) -> bool:
        """
        Determine if the measure value is greater than or equal to another.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is greater than or equal to the given object.
        """
        if isinstance(other, MeasureValue):
            other = other.value
        return self.value >= other
    
    def __le__(self, other: object) -> bool:
        """
        Determine if the measure value is less than or equal to another.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to compare with.

        Returns
        -------
        bool
            Whether the object is less than or equal to the given object.
        """
        if isinstance(other, MeasureValue):
            other = other.value
        return self.value <= other
    
    def __abs__(self) -> "MeasureValue":
        """
        Take the absolute value of the measure value.

        Returns
        -------
        MeasureValue
            A new MeasureValue object holding the absolute value of 
            the measure value.
        """
        return MeasureValue(abs(self.value), 
                            None if self.distribution is None 
                            else abs(self.distribution))
    
    def __neg__(self) -> "MeasureValue":
        """
        Perform the negation on the measure value.

        Returns
        -------
        MeasureValue
            The result of negation.
        """
        return MeasureValue(-self.value, 
                            None if self.distribution is None 
                            else -self.distribution)
    
    def __invert__(self) -> "MeasureValue":
        """
        Perform the bitwise NOT operation on the measure value.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to perform bitwise NOT with.

        Returns
        -------
        MeasureValue
            The result of bitwise NOT operation.
        """
        return MeasureValue(~self.value, 
                            None if self.distribution is None 
                            else ~self.distribution)
    
    def __add__(self, other: "MeasureValue") -> "MeasureValue":
        """
        Perform the addition on the measure value.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to add to the measure value.

        Returns
        -------
        MeasureValue
            The result of addition.
        """
        if self.distribution is None:
            if other.distribution is None:
                distribution = None
            else:
                distribution = other.distribution + self.value
        else:
            if other.distribution is None or not independentDistribution.get():
                distribution = self.distribution + other.value
            else:
                distribution = self.distribution + other.distribution
        return MeasureValue(self.value + other.value, distribution)
    
    def __sub__(self, other: "MeasureValue") -> "MeasureValue":
        """
        Perform the subtraction on the measure value.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to subtract from the measure value.

        Returns
        -------
        MeasureValue
            The result of subtraction.
        """
        if self.distribution is None:
            if other.distribution is None:
                distribution = None
            else:
                distribution = -other.distribution + self.value
        else:
            if other.distribution is None or not independentDistribution.get():
                distribution = self.distribution - other.value
            else:
                distribution = self.distribution - other.distribution
        return MeasureValue(self.value - other.value, distribution)
    
    def __mul__(self, other: object) -> "MeasureValue":
        """
        Perform the multiplication on the measure value.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to multiply with.

        Returns
        -------
        MeasureValue
            The result of multiplication.
        """
        if not isinstance(other, MeasureValue):
            return MeasureValue(self.value * other, 
                                None if self.distribution is None 
                                else self.distribution * other)
        
        if self.distribution is None:
            if other.distribution is None:
                distribution = None
            else:
                distribution = other.distribution * self.value
        else:
            if other.distribution is None or not independentDistribution.get():
                distribution = self.distribution * other.value
            else:
                distribution = self.distribution * other.distribution
        return MeasureValue(self.value * other.value, distribution)
    
    def __truediv__(self, other: object) -> "MeasureValue":
        """
        Perform the true division on the measure value.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to divide by.

        Returns
        -------
        MeasureValue
            The result of true division.
        """
        if not isinstance(other, MeasureValue):
            return MeasureValue(self.value / other, 
                                None if self.distribution is None 
                                else self.distribution / other)
        
        if self.distribution is None:
            if other.distribution is None:
                distribution = None
            else:
                distribution = other.distribution ** (-1) * self.value
        else:
            if other.distribution is None or not independentDistribution.get():
                distribution = self.distribution / other.value
            else:
                distribution = self.distribution / other.distribution
        return MeasureValue(self.value / other.value, distribution)
    
    def __rtruediv__(self, other: object) -> "MeasureValue":
        """
        Perform the reversed true division on the measure value.

        Parameters
        ----------
        other : object
            A numeric value that the measure value shall divide.

        Returns
        -------
        MeasureValue
            The result of reversed true division.
        """
        return MeasureValue(other / self.value, 
                            None if self.distribution is None 
                            else self.distribution ** (-1) * other)
    
    def __floordiv__(self, other: object) -> "MeasureValue":
        """
        Perform the floor division on the measure value.

        Parameters
        ----------
        other : object
            A MeasureValue object or numeric value to floor divide by.

        Returns
        -------
        MeasureValue
            The result of floor division.
        """
        if not isinstance(other, MeasureValue):
            return MeasureValue(self.value // other, 
                                None if self.distribution is None 
                                else self.distribution // other)
        
        if self.distribution is None:
            if other.distribution is None:
                distribution = None
            else:
                distribution = \
                    DiscreteDistribution([self.value]) // other.distribution
        else:
            if other.distribution is None or not independentDistribution.get():
                distribution = self.distribution // other.value
            else:
                distribution = self.distribution // other.distribution
        return MeasureValue(self.value // other.value, distribution)
    
    def __mod__(self, other: object) -> "MeasureValue":
        """
        Perform the modulo operation on the measure value.

        Parameters
        ----------
        other : object
            A numeric value to compute the modulo with.

        Returns
        -------
        MeasureValue
            The result of modulo operation.
        """
        return MeasureValue(self.value % other, 
                            None if self.distribution is None 
                            else self.distribution % other)
    
    def __pow__(self, other: object) -> "MeasureValue":
        """
        Perform the power operation on the measure value.

        Parameters
        ----------
        other : object
            A numeric value representing the exponent.

        Returns
        -------
        MeasureValue
            The result of power operation.
        """
        return MeasureValue(self.value ** other, 
                            None if self.distribution is None 
                            else self.distribution ** other)
    
    def __and__(self, other: "MeasureValue") -> "MeasureValue":
        """
        Perform the bitwise AND operation on the measure value.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to perform bitwise AND with.

        Returns
        -------
        MeasureValue
            The result of bitwise AND operation.
        """
        return MeasureValue(self.value & other.value, None)
    
    def __xor__(self, other: "MeasureValue") -> "MeasureValue":
        """
        Perform the bitwise XOR operation on the measure value.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to perform bitwise XOR with.

        Returns
        -------
        MeasureValue
            The result of bitwise XOR operation.
        """
        return MeasureValue(self.value ^ other.value, None)
    
    def __or__(self, other: "MeasureValue") -> "MeasureValue":
        """
        Perform the bitwise OR operation on the measure value.

        Parameters
        ----------
        other : MeasureValue
            A MeasureValue object to perform bitwise OR with.

        Returns
        -------
        MeasureValue
            The result of bitwise OR operation.
        """
        return MeasureValue(self.value | other.value, None)
    
    def __str__(self) -> str:
        """
        Get a string representation of the measure value.

        Returns
        -------
        str
            A string representing the single-point value.
        """
        return str(self.value)
    
    def clone(self) -> 'MeasureValue':
        """
        Clone the object.

        Returns
        -------
        MeasureValue
            A new MeasureValue object.
        """
        return MeasureValue(self.value, 
                            None if self.distribution is None 
                            else self.distribution.clone())
    
    @classmethod
    def fromDict(ClassType, classData: dict) -> 'MeasureValue':
        """
        Deserialize a dictionary to a MeasureValue.

        Parameters
        ----------
        classData : dict
            A dictionary holding the complete data of a measure value.

        Returns
        -------
        MeasureValue
            A MeasureValue constructed from the given dictionary.
        """
        newObject = ClassType(classData['value'])
        distribution = classData.get('dist', None)
        if distribution is not None:
            newObject.distribution = \
                DiscreteDistribution.fromDict(distribution)
        
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize to a dictionary.

        Returns
        -------
        dict
            A dictionary containing the class data.
        """
        return {'value': self.value, 
                'dist': None if self.distribution is None 
                        else self.distribution.toDict()}
    
    def isSingleValue(self) -> bool:
        """
        Check if the value can be represent by a single value.

        Returns
        -------
        bool
            Whether the value is a single value.
        """
        return self.distribution is None
