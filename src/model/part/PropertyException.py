#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 14:49:18 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class PropertyNotDeterminedException(Exception):
    def __init__(self, measureCount: int):
        self.measureCount = measureCount
    
    def __str__(self) -> str:
        return 'Unable to determine the property from {} provided measures.'.\
               format(self.measureCount)

class PropertyNameAmbiguousException(Exception):
    def __init__(self, names: list[str]):
        self.names = names
    
    def __str__(self) -> str:
        return 'The name of part property is ambiguous from the following '\
               'candidates: {}.'.format(', '.join('"{}"'.format(X) 
                                                  for X in self.names))

class PropertyValueInvalidException(Exception):
    def __init__(self, name: str, value: str):
        self.name = name
        self.value = value
    
    def __str__(self) -> str:
        return 'The property "{}" has an invalid value "{}"'.format(self.name, 
                                                                    self.value)

class PropertyNormalizationInvalidException(Exception):
    def __init__(self, name: str, value: str):
        self.name = name
        self.value = value
    
    def __str__(self) -> str:
        return 'The property "{}" has an invalid normalizing factor "{}"'.\
               format(self.name, self.value)

class PropertyInsufficientForStatisticException(Exception):
    def __init__(self, statisticName: str, propertyCount: int):
        self.statisticName = statisticName
        self.propertyCount = propertyCount
    
    def __str__(self) -> str:
        return 'The number of provided properties ({}) is insufficient for '\
               'calculating the statistic "{}"'.\
               format(self.propertyCount, self.statisticName)

class ReferencePropertyUnmatchedException(Exception):
    def __init__(self, propertyName: str, measureName: str):
        self.propertyName = propertyName
        self.measureName = measureName
    
    def __str__(self) -> str:
        return 'No matched reference property with measure "{}" was found '\
               'for the property "{}"'.format(self.measureName, 
                                              self.propertyName)
