#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 18:55:40 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from infrastructure.file.Genbank import GenbankFeature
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
            A string indicating the type of the unit to create.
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
            The genetic unit to write to file.
        dataFilename : str
            Path to write the unit.

        Returns
        -------
        None
        """
        with open(dataFilename, 'w') as dataFile:
            dataFile.write(json.dumps(unit.toDict()))
    
    @staticmethod
    def createFromGenbankFeature(feature: GenbankFeature, parentType: str, 
                                 qualifierKey: str = 'label') -> BaseUnit:
        """
        Create a BaseUnit object from a Genbank feature.

        Parameters
        ----------
        feature : GenbankFeature
            A GenbankFeature object holding a subsequence and its annotations 
            associated with a record in a Genbank file.
        parentType : str
            A string indicating the type of the parent unit of the unit 
            to create.
        qualifierKey : str, optional
            The key of the qualifier associated with the features, used to 
            determine the name of each subunit.
            The default is "label".

        Returns
        -------
        BaseUnit or NoneType
            A new BaseUnit object, or None if the given feature does not have 
            any supported unit type.
        """
        valid = False
        featureType = feature.key.lower()
        if parentType == 'transcription':
            if featureType in ('promoter', 'terminator', 'transcript', 
                               'mrna', 'rrna', 'trna', 'rbs', 'cds'):
                valid = True
        elif parentType == 'translation':
            if featureType in ('5\'utr', 'rbs', 'cds', '3\'utr'):
                valid = True
        
        if not valid:
            return None
        return BaseUnit(next(iter(value 
                                  for key, value in feature.qualifiers.items()  
                                  if key == qualifierKey), ''), 
                        unitType = featureType)
    
    @staticmethod
    def createFromGenbankFeatures(features: list[GenbankFeature], 
                                  unitType: str, name: str = '', 
                                  qualifierKey: str = 'label') -> BaseUnit:
        """
        Create a parent BaseUnit object from a series of Genbank features.

        Parameters
        ----------
        features : list[GenbankFeature]
            A list of GenbankFeature objects holding the subsequences and 
            annotations associated with a record in a Genbank file.
        unitType : str
            A string indicating the type of the unit to create.
        name : str, optional
            A string representing the name of the unit to create.
            The default is an empty string, i.e. determine the unit name from 
            the annotations in **features**.
        qualifierKey : str, optional
            The key of the qualifier associated with the features, used to 
            determine the name of each subunit.
            The default is "label".

        Returns
        -------
        BaseUnit
            A new BaseUnit object with subunits (children) created from 
            the given features.
        """
        subunits = [BaseUnitFactory.createFromGenbankFeature(X, unitType, 
                                                             qualifierKey)
                    for X in features]
        features = [X for X, Y in zip(features, subunits) if Y is not None]
        subunits = [X for X in subunits if X is not None]
        validSubunits = []
        unknownFeatures = []
        for i, subunit in enumerate(subunits):
            subunitType = subunit.unitType
            if len(validSubunits) == 0:
                if subunitType == 'promoter' and unitType == 'transcription':
                    # Beginning of a transcription unit
                    validSubunits.append(subunit)
                elif subunitType in ('5\'utr', 'rbs', 'cds') and \
                    unitType == 'translation':
                    # Beginning of a translation unit
                    validSubunits.append(subunit)
            else:
                if subunitType == 'terminator' and unitType == 'transcription':
                    if len(unknownFeatures) > 0:
                        validSubunits.append(
                            BaseUnitFactory.createFromGenbankFeatures(
                                                unknownFeatures, 'translation',
                                                qualifierKey = qualifierKey))
                    # Beginning of a transcription unit
                    validSubunits.append(subunit)
                    break
                elif subunitType == '3\'utr' and unitType == 'translation':
                    # End of a translation unit
                    break
                elif i == len(subunits) - 1 and \
                     subunitType == 'cds' and unitType == 'translation':
                    # End of a translation unit
                    validSubunits.append(subunit)
                    break
                else:
                    unknownFeatures.append(features[i])
        
        subunits = validSubunits
        if len(name) == 0 and len(subunits) > 0:
            name = '-'.join(X.name for X in subunits if len(X.name) > 0)
        if unitType == 'transcription' and len(subunits) > 1:
            parent = TranscriptionUnit(name, subunits[0], subunits[-1], 
                                       RNA = subunits[1] if len(subunits) > 2 
                                             else None)
        elif unitType == 'translation' and len(subunits) > 0:
            parent = TranslationUnit(name, subunits[-1], 
                                     RBS = subunits[0] if len(subunits) > 1 
                                           else None)
        else:
            parent = BaseUnit(name)
            parent.children = subunits
        
        return parent
