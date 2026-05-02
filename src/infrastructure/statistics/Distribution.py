#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr 13 18:59:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class DiscreteDistribution:
    """
    The class for describing discrete (point-wise) probablistic distribution.
    """
    def __init__(self, values: list[object] = None):
        """
        Initialize a DiscreteDistribution object.

        Parameters
        ----------
        values : list[object] or NoneType, optional
            A list of values of a same type representing the samples 
            (point mass) included in the distribution, or None if no sample.
            The default is None.

        Returns
        -------
        None.
        """
        if values is None:
            self.densityMap = dict()
        else:
            self.densityMap = {X: values.count(X) for X in set(values)}
    
    def __call__(self, value: object) -> int:
        """
        Get the probability density (mass) for a specific value.

        Parameters
        ----------
        value : object
            An object indicating a sample from the distribution.

        Returns
        -------
        int
            The probability density for the given value.
        """
        return self.densityMap.get(value, 0)
    
    def __eq__(self, other: "DiscreteDistribution") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : DiscreteDistribution
            A DiscreteDistribution object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.densityMap == other.densityMap
   
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        values = tuple(sorted(self.densityMap.keys()))
        return hash((values, tuple(self.densityMap[X] for X in values)))
    
    def __abs__(self) -> "DiscreteDistribution":
        """
        Take the absolute value of the sample values.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        newObject.densityMap = {abs(X): self.densityMap[X] + 
                                        self.densityMap.get(-X, 0) 
                                for X in self.densityMap.keys() if X >= 0}
        return newObject
    
    def __neg__(self) -> "DiscreteDistribution":
        """
        Perform the negation on the sample values.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        newObject.densityMap = {-X: Y for X, Y in self.densityMap.items()}
        return newObject
    
    def __invert__(self) -> "DiscreteDistribution":
        """
        Perform the bitwise NOT operation on the sample values.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        newObject.densityMap = {~X: Y for X, Y in self.densityMap.items()}
        return newObject
    
    def __add__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the addition on the sample values.

        Parameters
        ----------
        other : object
            A DiscreteDistribution object with which the distribution is 
            convolved, or a numeric object to add to the sample values.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        if isinstance(other, DiscreteDistribution):
            for X1, Y1 in self.densityMap.items():
                for X2, Y2 in other.densityMap.items():
                    result = X1 + X2
                    newObject.densityMap[result] = \
                        newObject.densityMap.get(result, 0) + Y1 * Y2
        else:
            newObject.densityMap = {X + other: Y 
                                    for X, Y in self.densityMap.items()}
        return newObject
    
    def __sub__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the subtraction on the sample values.

        Parameters
        ----------
        other : object
            A DiscreteDistribution object with which the distribution is 
            convolved, or a numeric object to subtract from the sample values.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        if isinstance(other, DiscreteDistribution):
            for X1, Y1 in self.densityMap.items():
                for X2, Y2 in other.densityMap.items():
                    result = X1 - X2
                    newObject.densityMap[result] = \
                        newObject.densityMap.get(result, 0) + Y1 * Y2
        else:
            newObject.densityMap = {X - other: Y 
                                    for X, Y in self.densityMap.items()}
        return newObject
    
    def __mul__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the multiplication on the sample values.

        Parameters
        ----------
        other : object
            A DiscreteDistribution object with which the distribution is 
            convolved, or a numeric value with which all sampled values are 
            multiplied.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        if isinstance(other, DiscreteDistribution):
            for X1, Y1 in self.densityMap.items():
                for X2, Y2 in other.densityMap.items():
                    result = X1 * X2
                    newObject.densityMap[result] = \
                        newObject.densityMap.get(result, 0) + Y1 * Y2
        else:
            newObject.densityMap = {X * other: Y 
                                    for X, Y in self.densityMap.items()}
        return newObject
    
    def __truediv__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the true division on the sample values.

        Parameters
        ----------
        other : object
            A DiscreteDistribution object with which the distribution is 
            convolved, or a numeric value by which all sampled values are 
            divided.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        if isinstance(other, DiscreteDistribution):
            for X1, Y1 in self.densityMap.items():
                for X2, Y2 in other.densityMap.items():
                    result = X1 / X2
                    newObject.densityMap[result] = \
                        newObject.densityMap.get(result, 0) + Y1 * Y2
        else:
            newObject.densityMap = {X / other: Y 
                                    for X, Y in self.densityMap.items()}
        return newObject
    
    def __floordiv__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the floor division on the sample values.

        Parameters
        ----------
        other : object
            A DiscreteDistribution object with which the distribution is 
            convolved, or a numeric value by which all sampled values are 
            floor divided.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        if isinstance(other, DiscreteDistribution):
            for X1, Y1 in self.densityMap.items():
                for X2, Y2 in other.densityMap.items():
                    result = X1 // X2
                    newObject.densityMap[result] = \
                        newObject.densityMap.get(result, 0) + Y1 * Y2
        else:
            newObject.densityMap = {X // other: Y 
                                    for X, Y in self.densityMap.items()}
        return newObject
    
    def __mod__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the modulo operation on the sample values.

        Parameters
        ----------
        other : object
            A numeric value to compute the modulo with.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        newObject.densityMap = {X % other: Y 
                                for X, Y in self.densityMap.items()}
        return newObject
    
    def __pow__(self, other: object) -> "DiscreteDistribution":
        """
        Perform the power operation on the sample values.

        Parameters
        ----------
        other : object
            A numeric value representing the exponent.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object with transformed sampled values.
        """
        newObject = DiscreteDistribution()
        newObject.densityMap = {X ** other: Y 
                                for X, Y in self.densityMap.items()}
        return newObject
    
    def clone(self) -> 'DiscreteDistribution':
        """
        Clone the object.

        Returns
        -------
        DiscreteDistribution
            A new DiscreteDistribution object.
        """
        newObject = DiscreteDistribution()
        newObject.densityMap = self.densityMap.copy()
        return newObject
    
    @classmethod
    def fromDict(ClassType, classData: dict) -> 'DiscreteDistribution':
        """
        Deserialize a dictionary to a DiscreteDistribution.

        Parameters
        ----------
        classData : dict
            A dictionary holding the complete data of a sample values.

        Returns
        -------
        DiscreteDistribution
            A DiscreteDistribution constructed from the given dictionary.
        """
        values = classData['values']
        newObject = DiscreteDistribution()
        newObject.densityMap = dict(zip(values, 
                                        classData.get('densities', 
                                                      [1] * len(values))))
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize to a dictionary.

        Returns
        -------
        dict
            A dictionary containing the class data.
        """
        values = list(self.densityMap.keys())
        result = {'values': values}
        if any(X != 1 for X in self.densityMap.values()):
            result['densities'] = [self.densityMap[X] for X in values]
        return result
    
    def values(self) -> list[object]:
        """
        Get unique samples (support) from the distribution.

        Returns
        -------
        list[object]
            A list of objects representing all the unique samples in 
            the distribution.
        """
        return sorted(self.densityMap.keys())
    
    def samples(self) -> list[object]:
        """
        Get all samples from the distribution.

        Returns
        -------
        list[object]
            A list of objects representing all the samples (point-mass) 
            included in the distribution.
        """
        return [Z for X, Y in self.densityMap.items() for Z in ([X] * Y)]
