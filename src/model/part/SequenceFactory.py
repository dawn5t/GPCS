#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 11:11:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from .Sequence import PartSequence


class PartSequenceFactory:
    """
    The base class of factories for PartSequence.
    """
    @staticmethod
    def createFromJsonFile(jsonFilename: str) -> PartSequence:
        """
        Create a BaseFunctionality object from a JSON file.

        Parameters
        ----------
        jsonFilename : str
            A string representing the path to a JSON file containing 
            the part sequence.

        Returns
        -------
        BaseFunctionality
            A new PartSequence object.
        """
        with open(jsonFilename, 'r') as jsonFile:
            data = json.loads(jsonFile.read())
            return PartSequence(sequence = data.get('sequence', ''), 
                                start = data.get('start', None), 
                                insertStart = data.get('insertStart', 0), 
                                insertStop = data.get('insertStop', None))
    
    @staticmethod
    def dumpToDataFile(sequence: PartSequence, jsonFilename: str):
        """
        Write functionalities to a data file (TSV).

        Parameters
        ----------
        sequence: PartSequence
            The part sequence to write to file.
        jsonFilename : str
            Path to write the sequence.

        Returns
        -------
        None
        """
        with open(jsonFilename, 'w') as jsonFile:
            jsonFile.write(json.dumps(sequence.toDict()))
