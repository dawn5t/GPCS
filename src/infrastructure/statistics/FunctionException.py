#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon May  4 21:21:42 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class InsufficientSampleCountException(Exception):
    def __init__(self, functionName: str, minCount: int, actualCount: int):
        self.functionName = functionName
        self.minCount = minCount
        self.actualCount = actualCount
    
    def __str__(self) -> str:
        return 'The statistical function "{}" required at least {} samples '\
               'to calculate, but {} samples were provided.'.\
               format(self.functionName, self.minCount, self.actualCount)
