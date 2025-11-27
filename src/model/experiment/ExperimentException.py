#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 16:32:16 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

class ExperimentNotFoundException(Exception):
    def __init__(self, experimentID: int):
        self.experimentID = experimentID
    
    def __str__(self) -> str:
        return 'The experiment of ID {} was not found in the database.'.\
               format(self.experimentID)

class RecordIdDuplicatedException(Exception):
    def __init__(self, experimentID: int, recordID: int):
        self.experimentID = experimentID
        self.recordID = recordID
    
    def __str__(self) -> str:
        return 'A record of ID "{}" already exists in the experiment "{}"'.\
               format(self.recordID, self.experimentID)

class ContextIdsNotFoundException(Exception):
    def __init__(self, contextIDs: list[int]):
        self.contextIDs = contextIDs
    
    def __str__(self) -> str:
        return 'contexts of following identity not found in the database: {}'.\
               format(','.join(str(X) for X in self.contextIDs))

class ContextNamesNotFoundException(Exception):
    def __init__(self, contextNames: list[str]):
        self.contextNames = contextNames
    
    def __str__(self) -> str:
        return 'contexts of following name not found in the database: {}'.\
               format(','.join(str(X) for X in self.contextNames))

class PartIdsNotFoundException(Exception):
    def __init__(self, partIDs: list[int]):
        self.partIDs = partIDs
    
    def __str__(self) -> str:
        return 'parts of following identity not found in the database: {}'.\
               format(','.join(str(X) for X in self.partIDs))

class PartNamesNotFoundException(Exception):
    def __init__(self, partNames: list[str]):
        self.partNames = partNames
    
    def __str__(self) -> str:
        return 'parts of following name not found in the database: {}'.\
               format(','.join(str(X) for X in self.partNames))
