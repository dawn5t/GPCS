#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov  8 19:29:27 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class FilterNameInvalidException(Exception):
    def __init__(self, name: str):
        self.name = name
    
    def __str__(self) -> str:
        return 'The filter name "{}" is not valid.'.format(self.name)

class FilterNotApplicableException(Exception):
    def __init__(self, name: str, value: str):
        self.name = name
        self.value = value
    
    def __str__(self) -> str:
        return 'The filter "{}" is not applicable to value "{}".'.\
               format(self.name, self.value)

class FilterValueTypeErrorException(Exception):
    def __init__(self, value: str, valueType: str):
        self.value = value
        self.valueType = valueType
    
    def __str__(self) -> str:
        return 'The filter value "{}" of type "{}" is not valid.'.\
               format(self.value, self.valueType)
