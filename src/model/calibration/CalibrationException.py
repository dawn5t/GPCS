#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Feb  4 10:33:16 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class CalibrationNotFoundException(Exception):
    def __init__(self, calibrationID: int):
        self.calibrationID = calibrationID
    
    def __str__(self) -> str:
        return 'The calibration of ID {} was not found in the database.'.\
               format(self.calibrationID)
