#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:16:12 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class PartNotFoundException(Exception):
    def __init__(self, partID: int):
        self.partID = partID
    
    def __str__(self) -> str:
        return 'The part of ID {} was not found in the database.'.\
               format(self.partID)
