#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Mar 10 21:23:12 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class MeasureUnitInconsistentException(Exception):
    def __init__(self, units: list[str]):
        self.units = units
    
    def __str__(self) -> str:
        return 'Unable to determine the consensus unit from measures with '\
               'different units: {}'.format(','.join(self.units))
   