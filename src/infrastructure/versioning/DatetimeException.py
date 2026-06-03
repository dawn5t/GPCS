#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jun  3 17:23:45 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class DateInvalidException(Exception):
    def __init__(self, date: str, validFormat: str):
        self.date = date
        self.validFormat = validFormat
    
    def __str__(self) -> str:
        return 'The experiment date "{}" is invalid; '\
               'the valid format is "{}"'.format(self.date, self.validFormat)
