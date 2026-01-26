#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 10:45:37 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class MethodNotFoundException(Exception):
    def __init__(self, methodID: int):
        self.methodID = methodID
    
    def __str__(self) -> str:
        return 'The method of ID {} was not found in the database.'.\
               format(self.methodID)
