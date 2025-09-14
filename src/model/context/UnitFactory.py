#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 18:55:40 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from .Unit import BaseUnit, TranscriptionUnit, TranslationUnit


class BaseUnitFactory:
    """
    The factory class for BaseUnit.
    """
    @staticmethod
    def availableUnit() -> list[str]:
        """
        Get the supported types of unit.

        Returns
        -------
        list[str]
            A list of string representing the supported genetic units.
        """
        return ['transcription', 'translation']
    
    @staticmethod
    def createFromFile(unitType: str, dataFilename: str) -> BaseUnit:
        """
        Create a BaseUnit object from a data file.

        Parameters
        ----------
        unitType : str
            A string indicating the unitType of the unit to create.
        dataFilename : str
            A string representing the path to a JSON file containing 
            the component units of the unit.

        Returns
        -------
        BaseUnit
            A new BaseUnit object.
        """
        with open(dataFilename, 'r') as dataFile:
            data = json.loads(dataFile.read())
        if unitType == 'transcription':
            return TranscriptionUnit.fromDict(data)
        if unitType == 'translation':
            return TranslationUnit.fromDict(data)
        else:
            return BaseUnit.fromDict(data)
    
    @staticmethod
    def dumpToDataFile(unit: BaseUnit, dataFilename: str):
        """
        Write a unit to a JSON file.

        Parameters
        ----------
        unit : BaseUnit
            The genetic to write to file.
        dataFilename : str
            Path to write the records.

        Returns
        -------
        None
        """
        with open(dataFilename, 'w') as dataFile:
            dataFile.write(json.dumps(unit.toDict()))
