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
