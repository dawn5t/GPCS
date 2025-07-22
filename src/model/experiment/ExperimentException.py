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
