#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 10:50:07 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class ContextTypeUnsupportedException(Exception):
    def __init__(self, contextType: str):
        self.contextType = contextType
    
    def __str__(self) -> str:
        return 'The context type "{}" is not supported.'.\
               format(self.contextType)

class ContextNotFoundException(Exception):
    def __init__(self, contextID: int):
        self.contextID = contextID
    
    def __str__(self) -> str:
        return 'The context of ID {} was not found in the database.'.\
               format(self.contextID)

class ContextNotFoundInFileException(Exception):
    def __init__(self, startFeature: str, stopFeature: str):
        self.startFeature = startFeature
        self.stopFeature = stopFeature
    
    def __str__(self) -> str:
        return 'The context delimited by "{}" and "{}" was not found '\
               'in the file.'.format(self.startFeature, self.stopFeature)
