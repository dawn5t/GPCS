#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:16:12 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class PartFunctionalityUnsupportedException(Exception):
    def __init__(self, functionality: str):
        self.functionality = functionality
    
    def __str__(self) -> str:
        return 'The part functionality "{}" is not supported.'.\
               format(self.functionality)

class PartNotFoundException(Exception):
    def __init__(self, partID: int):
        self.partID = partID
    
    def __str__(self) -> str:
        return 'The part of ID {} was not found in the database.'.\
               format(self.partID)

class PartNotFoundInFileException(Exception):
    def __init__(self, partName: str):
        self.partName = partName
    
    def __str__(self) -> str:
        return 'The part "{}" was not found in the file.'.format(self.partName)
