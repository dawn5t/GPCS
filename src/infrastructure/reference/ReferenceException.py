#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Oct 10 16:57:36 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class ReferenceNotFoundException(Exception):
    def __init__(self, ID: int, referenceType: str, 
                 namespace: str = ''):
        self.ID = ID
        self.referenceType = referenceType
        self.namespace = namespace
    
    def __str__(self) -> str:
        return 'The reference of ID {} was not found in the database.'.\
               format(self.ID)

class ReferenceNotExistException(Exception):
    def __init__(self, ID: str, referenceType: str, namespace: str = ''):
        self.ID = ID
        self.referenceType = referenceType
        self.namespace = namespace
    
    def __str__(self) -> str:
        return 'The reference {} of ID {} was not found{}.'.\
               format(self.referenceType, self.ID, 
                      'in "{}"'.format(self.namespace) if self.namespace 
                      else '')

class ReferenceTypeUnknownException(Exception):
    def __init__(self, ID: str):
        self.ID = ID
    
    def __str__(self) -> str:
        return 'The reference "{}" has unknown type and cannot be resolved.'.\
               format(self.ID)
