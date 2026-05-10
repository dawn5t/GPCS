#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Mar 10 21:23:12 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class MeasureUnitInconsistentException(Exception):
    def __init__(self, units: list):
        self.units = [str(X) for X in units]
    
    def __str__(self) -> str:
        return 'Unable to determine the consensus unit from measures with '\
               'different units: {}'.format(','.join(self.units))

class MeasureUnitPrefixMismatchException(Exception):
    def __init__(self, prefixes: list):
        self.prefixes = prefixes
    
    def __str__(self) -> str:
        return 'Unable to perform measure units with different prefixes: {}'.\
               format(','.join(self.prefixes))
