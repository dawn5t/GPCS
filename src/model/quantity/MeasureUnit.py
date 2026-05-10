#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed May  6 14:49:30 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .MeasureException import \
    MeasureUnitInconsistentException, MeasureUnitPrefixMismatchException


class UnitPrefix:
    """
    The class for prefixes (factors) of measure units.
    """
    prefixFactorMap = {
        '': 1, 
        'k': 1E3, 'M': 1E6, 'G': 1E9, 'T': 1E12, 'P': 1E15, 'E': 1E18, 
        'Z': 1E21, 
        'm': 1E-3, 'μ': 1E-6, 'u': 1E-6, 'n': 1E-9, 'p': 1E-12, 'f': 1E-15, 
        'a': 1E-18, 'z': 1E-21
    }
    
    def __init__(self, name: str, factor: float):
        """
        Initialize a UnitPrefix object.

        Parameters
        ----------
        name : str
            The name of the prefix.
        factor : float
            The factor signified by the prefix.

        Returns
        -------
        None.
        """
        self.name = name
        self.factor = factor
    
    def __eq__(self, other: "UnitPrefix") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : UnitPrefix
            A UnitPrefix object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.factor == other.factor
   
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash((self.name, self.factor))
    
    def __mul__(self, other: object) -> "UnitPrefix":
        """
        Perform the multiplication on the unit prefix.

        Parameters
        ----------
        other : object
            A UnitPrefix object or numeric value to multiply with.

        Returns
        -------
        UnitPrefix
            The result of multiplication.
        """
        if not isinstance(other, UnitPrefix):
            return self
        return self.fromFactor(self.factor * other.factor)
    
    __rmul__ = __mul__
    
    def __truediv__(self, other: object) -> "UnitPrefix":
        """
        Perform the true division on the unit prefix.

        Parameters
        ----------
        other : object
            A UnitPrefix object or numeric value to divide by.

        Returns
        -------
        UnitPrefix
            The result of true division.
        """
        if other is None:
            return self
        return self.fromFactor(self.factor / other.factor)
    
    def __pow__(self, other: object) -> "UnitPrefix":
        """
        Perform the power operation on the unit prefix.

        Parameters
        ----------
        other : object
            A numeric value representing the exponent.

        Returns
        -------
        UnitPrefix
            The result of power operation.
        """
        return self.fromFactor(self.factor ** other)
    
    def __str__(self) -> str:
        """
        Get a string representation of the unit prefix.

        Returns
        -------
        str
            A string representing the single-point value.
        """
        return str(self.name)
    
    def clone(self) -> 'UnitPrefix':
        """
        Clone the object.

        Returns
        -------
        UnitPrefix
            A new UnitPrefix object.
        """
        return UnitPrefix(self.name, self.factor)
    
    @classmethod
    def fromFactor(ClassType, factor: int) -> 'UnitPrefix':
        """
        Parse a string to a UnitPrefix.

        Parameters
        ----------
        factor : int
            An integer representing a factor signified by the unit.

        Returns
        -------
        UnitPrefix or NoneType
            A UnitPrefix constructed from the given factor, or None if no unit 
            prefix corresponds to the give factor.
        """
        prefix = next(iter(X for X, Y in ClassType.prefixFactorMap.items() 
                           if Y == factor), None)
        if prefix is not None:
            return UnitPrefix(prefix, factor)
        return None
    
    @classmethod
    def fromString(ClassType, prefix: str) -> 'UnitPrefix':
        """
        Parse a string into a UnitPrefix.

        Parameters
        ----------
        prefix : string
            A string representing a unit prefix.

        Returns
        -------
        UnitPrefix or NoneType
            A UnitPrefix constructed from the given string, or None if no unit 
            prefix can be found in the string.
        """
        if prefix in ClassType.prefixFactorMap:
            return ClassType(prefix, ClassType.prefixFactorMap[prefix])
        return None

class BaseMeasureUnit:
    """
    The base class for the unit part of values of measurement.
    """
    def __init__(self, name: str = '', power: int = 1, 
                 prefix: UnitPrefix = None):
        """
        Initialize a BaseMeasureUnit object.

        Parameters
        ----------
        name : str, optional
            The name of the basic unit (without any prefix).
            The default is an empty string, i.e. pure numeric factor.
        power : int, optional
            The power (superscript) to the unit. The default is 1.
        prefix : UnitPrefix, optional
            A UnitPrefix object representing the prefix to the unit, or 
            NoneType if no prefix.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.power = power
        self.prefix = prefix
    
    def __eq__(self, other: "BaseMeasureUnit") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseMeasureUnit
            A BaseMeasureUnit object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.name == other.name and \
               self.power == other.power and \
               self.prefix == other.prefix
   
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash((self.name, self.power, self.prefix))
    
    def __mul__(self, other: object) -> "BaseMeasureUnit":
        """
        Perform the multiplication on the measure unit.

        Parameters
        ----------
        other : object
            A BaseMeasureUnit object or numeric value to multiply with.

        Returns
        -------
        BaseMeasureUnit
            The result of multiplication.
        """
        if not isinstance(other, BaseMeasureUnit):
            return self
        if type(other) != BaseMeasureUnit:
            return other.__rmul__(self)
        if other.name != self.name:
            raise MeasureUnitInconsistentException([self.name, other.name])
        if other.prefix != self.prefix:
            raise MeasureUnitPrefixMismatchException([self.prefix,other.prefix])
        return BaseMeasureUnit(self.name, self.power+other.power, self.prefix)
    
    __rmul__ = __mul__
    
    def __truediv__(self, other: object) -> "BaseMeasureUnit":
        """
        Perform the true division on the measure unit.

        Parameters
        ----------
        other : object
            A BaseMeasureUnit object or numeric value to divide by.

        Returns
        -------
        BaseMeasureUnit
            The result of true division.
        """
        if not isinstance(other, BaseMeasureUnit):
            return self
        if type(other) != BaseMeasureUnit:
            return other.__truediv__(self)
        if other.name != self.name:
            raise MeasureUnitInconsistentException([self.name, other.name])
        if other.prefix != self.prefix:
            raise MeasureUnitPrefixMismatchException([self.prefix,other.prefix])
        return BaseMeasureUnit(self.name, self.power-other.power, self.prefix)
    
    def __rtruediv__(self, other: object) -> "BaseMeasureUnit":
        """
        Perform the reversed true division on the measure unit.

        Parameters
        ----------
        other : object
            A BaseMeasureUnit object or numeric value to divide by.

        Returns
        -------
        BaseMeasureUnit
            The result of reversed true division.
        """
        if isinstance(other, BaseMeasureUnit):
            return other.__truediv__(self)
        return self ** (-1)
    
    def __pow__(self, other: object) -> "BaseMeasureUnit":
        """
        Perform the power operation on the measure unit.

        Parameters
        ----------
        other : object
            A numeric value representing the exponent.

        Returns
        -------
        BaseMeasureUnit
            The result of power operation.
        """
        return BaseMeasureUnit(self.name, self.power * other, self.prefix)
    
    def __str__(self) -> str:
        """
        Get a string representation of the measure unit.

        Returns
        -------
        str
            A string representing the single-point value.
        """
        if len(self.name) == 0:
            return ''
        return str('{}{}{}'.format(self.prefix or '', self.name, 
                                   '' if self.power == 0 or self.power == 1 
                                   else '^{}'.format(self.power) 
                                   if self.power >= 0 
                                   else '^({})'.format(self.power)))
    
    def clone(self) -> 'BaseMeasureUnit':
        """
        Clone the object.

        Returns
        -------
        BaseMeasureUnit
            A new BaseMeasureUnit object.
        """
        return BaseMeasureUnit(self.name, self.power, self.prefix)
    
    @classmethod
    def fromString(ClassType, unitString: str) -> 'BaseMeasureUnit':
        """
        Parse a string into a BaseMeasureUnit.

        Parameters
        ----------
        unitString : string
            A string representing a measure unit.

        Returns
        -------
        BaseMeasureUnit
            A BaseMeasureUnit constructed from the given string.
        """
        if unitString.isdigit():
            return BaseMeasureUnit()
        
        invalidCharacter = next(iter(X for X in unitString 
                                     if X == '.' or X == '/'), None)
        if invalidCharacter is not None:
            raise ValueError('Invalid character in the basic unit string: '
                             '"{}"'.format(invalidCharacter))
        
        if '^' in unitString:
            name, powerString = unitString.rsplit('^', 1)
            if powerString.startswith('('):
                power = int(powerString.strip('()'))
            else:
                power = int(powerString)
        else:
            name = unitString
            power = 1
        
        prefix = None
        if len(name) > 1:
            for key in UnitPrefix.prefixFactorMap:
                if len(key) > 0 and name.startswith(key):
                    prefix = UnitPrefix.fromString(key)
                    name = name[len(key):]
                    break
        
        return ClassType(name, power, prefix)
    
    def similarTo(self, other: "BaseMeasureUnit") -> bool:
        """
        Assess the similarity of the unit.

        Parameters
        ----------
        other : "BaseMeasureUnit"
            A BaseMeasureUnit object or a numeric value to compare with.

        Returns
        -------
        bool
            Whether the unit is similar to the given unit.
        """
        if isinstance(other, BaseMeasureUnit):
            return self.name == other.name
        return (self.power == 0 or len(self.name) == 0)

class CompoundMeasureUnit(BaseMeasureUnit):
    """
    The class for compound units of a value of measurement.
    """
    def __init__(self, components: list[BaseMeasureUnit], name: str = ''):
        """
        Initialize a CompoundMeasureUnit object.

        Parameters
        ----------
        components : list[BaseMeasureUnit]
            The multiplicative components (subunits) of the unit.
        name : str, optional
            The name of the basic unit (without any prefix).
            The default is an empty string, i.e. the name shall be determined 
            from its components.

        Returns
        -------
        None.
        """
        components = [(Y for Y in X.components) 
                      if isinstance(X, CompoundMeasureUnit) 
                      else (X,) 
                      for X in components]
        self.components = [Y for X in components for Y in X]
        super().__init__(str(self))
    
    def __contains__(self, other: "BaseMeasureUnit") -> bool:
        """
        Check if the compound unit contains a base unit.

        Parameters
        ----------
        other : "BaseMeasureUnit"
            A BaseMeasureUnit object to check.

        Returns
        -------
        bool
            Whether the unit contains the given unit.
        """
        return any(X.name == other.name for X in self.components)
        
    def __eq__(self, other: "CompoundMeasureUnit") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : CompoundMeasureUnit
            A CompoundMeasureUnit object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               len(self.components) == len(other.components) and \
               all(X in self.components for X in other.components)
   
    def __hash__(self) -> int:
        """
        Overrides BaseMeasureUnit.__hash__().
        """
        return hash(tuple(sorted(hash(X) for X in self.components)))
    
    def __mul__(self, other: BaseMeasureUnit) -> "BaseMeasureUnit":
        """
        Overrides BaseMeasureUnit.__mul__().
        """
        if not isinstance(other, BaseMeasureUnit):
            return self
        if isinstance(other, CompoundMeasureUnit):
            return CompoundMeasureUnit(self.components + 
                                       other.components).simplify()
        return CompoundMeasureUnit(self.components + [other]).simplify()
    
    __rmul__ = __mul__
    
    def __truediv__(self, other: BaseMeasureUnit) -> "BaseMeasureUnit":
        """
        Overrides BaseMeasureUnit.__truediv__().
        """
        if not isinstance(other, BaseMeasureUnit):
            return self
        if isinstance(other, CompoundMeasureUnit):
            return CompoundMeasureUnit(self.components + 
                                       [1 / X 
                                        for X in other.components]).simplify()
        return CompoundMeasureUnit(self.components + [1 / other]).simplify()
    
    def __rtruediv__(self, other: object) -> "BaseMeasureUnit":
        """
        Overrides BaseMeasureUnit.__rtruediv__().
        """
        return CompoundMeasureUnit([1 / X for X in self.components]).simplify()
    
    def __pow__(self, other: object) -> "BaseMeasureUnit":
        """
        Overrides BaseMeasureUnit.__pow__().
        """
        return CompoundMeasureUnit([X ** other 
                                    for X in self.components]).simplify()
    
    def __str__(self) -> str:
        """
        Overrides BaseMeasureUnit.__str__().
        """
        numerator = '.'.join(str(X) 
                             for i, X in enumerate(self.components)
                             if X.power > 0)
        denominator = '/'.join('{}'.format(X ** (-1)) 
                               for i, X in enumerate(self.components) 
                               if X.power < 0)
        if len(denominator) > 0:
            if len(numerator) > 0:
                return '{}/{}'.format(numerator, denominator)
            return '1/{}'.format(denominator)
        return numerator
    
    def clone(self) -> 'CompoundMeasureUnit':
        """
        Clone the object.

        Returns
        -------
        CompoundMeasureUnit
            A new CompoundMeasureUnit object.
        """
        return CompoundMeasureUnit([X.clone() for X in self.components])
    
    @classmethod
    def fromString(ClassType, unitString: str) -> 'BaseMeasureUnit':
        """
        Overrides BaseMeasureUnit.fromString().
        """
        components = []
        operator = None
        symbol = ''
        for character in unitString:
            if character in ('.', '*', '/'):
                if len(symbol) == 0:
                    continue
                unit = BaseMeasureUnit.fromString(symbol)
                components.append(unit ** (-1) if operator == '/' else unit)
                operator = character
                symbol = ''
            else:
                symbol += character
        if len(symbol) > 0:
            unit = BaseMeasureUnit.fromString(symbol)
            components.append(unit ** (-1) if operator == '/' else unit)
        
        return ClassType(components).simplify()
    
    def getComponent(self, name: str) -> BaseMeasureUnit:
        """
        Get a component of the unit by its name.

        Parameters
        ----------
        name : str
            The name of a component unit.

        Returns
        -------
        BaseMeasureUnit
            The component unit that has the given name.
        """
        return next(iter(X for X in self.components if X.name == name))
    
    def simplify(self) -> BaseMeasureUnit:
        """
        Simplify the unit, and reduce it to a base unit if possible.

        Returns
        -------
        BaseMeasureUnit
            A reduced unit.
        """
        uniqueUnits = set((X.name, X.prefix) for X in self.components 
                          if X.power != 0 and len(X.name) > 0)
        uniqueUnits = sorted(uniqueUnits)
        unitPowerMap = {X: sum(Y.power for Y in self.components 
                               if (Y.name, Y.prefix) == X)
                        for X in uniqueUnits}
        nonReducibleCount = sum(1 if X != 0 else 0 
                                for X in unitPowerMap.values())
        if nonReducibleCount == 0:
            return BaseMeasureUnit()
        if nonReducibleCount == 1:
            name = next(iter(X[0] for X, Y in unitPowerMap.items() if Y != 0))
            return next(iter(X for X in self.components if X.name == name))
        return CompoundMeasureUnit([BaseMeasureUnit(X, Z, Y) 
                                    for (X, Y), Z in unitPowerMap.items()])
