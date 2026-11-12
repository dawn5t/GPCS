#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 18:55:40 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from infrastructure.file.Sequence import SequenceFeature
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from infrastructure.search.Entity import BasePartSearch
from .Unit import BaseUnit, ReplicationUnit, TranscriptionUnit, TranslationUnit


class BaseUnitFactory:
    """
    The factory class for BaseUnit.
    """
    unitTypeMap = {
        'replication': ReplicationUnit, 
        'transcription': TranscriptionUnit, 
        'translation': TranslationUnit
    }
    @staticmethod
    def availableUnit() -> list[str]:
        """
        Get the supported types of unit.

        Returns
        -------
        list[str]
            A list of string representing the supported genetic units.
        """
        return list(BaseUnitFactory.unitTypeMap.keys())
    
    @staticmethod
    def createFromDict(classData: dict, unitType: str = '') -> BaseUnit:
        """
        Deserialize a dictionary to a BaseUnit object.

        Parameters
        ----------
        classData : dict
            A dictionary holding the complete data of a genetic unit.
        unitType : str, optional
            A string indicating the type of the unit to create.
            The default is an empty string, i.e. try to determine the unit 
            type from **classData**.

        Returns
        -------
        BaseUnit
            A new BaseUnit object.
        """
        if unitType == '':
            unitType = classData.get('unitType', '')
        classType = BaseUnitFactory.unitTypeMap.get(unitType, BaseUnit)
        newObject = classType(classData['name'], 
                              references = 
                              ReferenceList.fromDict(
                                  classData.get('references', '')))
        newObject.unitType = unitType
        newObject.children = [BaseUnitFactory.createFromDict(X) 
                              if X is not None else None 
                              for X in classData.get('children', [])]
        return newObject
    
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
        return BaseUnitFactory.createFromDict(data)
    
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
    def createFromMultipleUnit(units: list[BaseUnit], name: str = '', 
                               unitType: str = None) -> BaseUnit:
        """
        Create a BaseUnit object from multiple controller units.

        Parameters
        ----------
        units : list[BaseUnit]
            A list of BaseUnit objects to merge into a single unit
        name : str, optional
            A string representing the name of the new unit.
            The default is an empty string, i.e. the name shall be 
            automatically determined from its components.
        unitType : str or NoneType, optional
            A string representing the type of the new unit, or None if 
            the type shall be automatically determined from its components.
            The default is None.

        Returns
        -------
        BaseUnit
            A new BaseUnit object containing **units** as its children.
        """
        if any(X is not None for X in units):
            jointName = '-'.join(X.name for X in units 
                                 if X is not None and len(X.name) > 0)
            unitTypes = set(X.unitType for X in units if X is not None)
        else:
            jointName = ''
            unitTypes = set()
        
        if len(name) == 0:
            name = jointName
        if unitType is None:
            unitType = next(iter(X for X in BaseUnitFactory.availableUnit() 
                                 if X in unitTypes), '')
        references = ReferenceList([Y for X in units if X is not None 
                                    for Y in X.references])
        newUnit = BaseUnit(name, 'replication', references)
        newUnit.children = units
        return newUnit
    
    @staticmethod
    def createFromSequenceFeature(feature: SequenceFeature, parentType: str, 
                                  qualifierKey: str = 'label', 
                                  partMapper: BasePartSearch = None) \
                                 -> BaseUnit:
        """
        Create a BaseUnit object from a sequence feature.

        Parameters
        ----------
        feature : SequenceFeature
            A SequenceFeature object holding a subsequence and its annotations 
            associated with a record in a sequence file.
        parentType : str
            A string indicating the type of the parent unit of the unit 
            to create.
        qualifierKey : str, optional
            The key of the qualifier associated with the features, used to 
            determine the name of each subunit.
            The default is "label".
        partMapper : BasePartSearch or NoneType, optional
            A BasePartSearch object providing the part searching service for 
            creating reference items, or None if no reference shall be created.
            The default is None.

        Returns
        -------
        BaseUnit or NoneType
            A new BaseUnit object, or None if the given feature does not have 
            any supported unit type.
        """
        valid = parentType == 'other'
        featureType = feature.key.lower()
        if parentType == 'replication':
            if featureType in ('rep_origin', 'promoter', 'terminator', 
                               'transcript', 'mrna', 'rrna', 'trna', 
                               '5\'utr', 'rbs', 'cds', '3\'utr'):
                valid = True
        if parentType == 'transcription':
            if featureType in ('promoter', 'terminator', 'transcript', 
                               'mrna', 'rrna', 'trna', 
                               '5\'utr', 'rbs', 'cds', '3\'utr'):
                valid = True
        elif parentType == 'translation':
            if featureType in ('5\'utr', 'rbs', 'cds', '3\'utr'):
                valid = True
        
        if not valid:
            return None
        
        references = None
        if partMapper is not None and len(feature.sequence) > 0:
            matchedParts = partMapper.searchBySequence(feature.sequence)
            references = ReferenceList([BaseReferenceFactory.
                                        createFromNamespaceAndID('internal', 
                                                                 'part',str(X))
                                        for X in matchedParts])
        
        return BaseUnit(next(iter(str(value) 
                                  for key, value in feature.qualifiers.items()  
                                  if key == qualifierKey), ''), 
                        unitType = featureType, references = references)
    
    @staticmethod
    def createFromSequenceFeatures(features: list[SequenceFeature], 
                                   unitType: str, name: str = '', 
                                   qualifierKey: str = 'label', 
                                   partMapper: BasePartSearch = None) \
                                  -> BaseUnit:
        """
        Create a parent BaseUnit object from a series of sequence features.

        Parameters
        ----------
        features : list[SequenceFeature]
            A list of SequenceFeature objects holding the subsequences and 
            annotations associated with a record in a sequence file.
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
        partMapper : BasePartSearch or NoneType, optional
            A BasePartSearch object providing the part searching service for 
            creating reference items, or None if no reference shall be created.
            The default is None.

        Returns
        -------
        BaseUnit
            A new BaseUnit object with subunits (children) created from 
            the given features.
        """
        children = [BaseUnitFactory.createFromSequenceFeature(X, unitType, 
                                                             qualifierKey, 
                                                             partMapper)
                    for X in features]
        children = [X for X in children if X is not None]
        
        if unitType == 'replication':
            subunits = BaseUnitFactory.createMultipleFromSequenceFeatures(
                            features, 'transcription', qualifierKey,partMapper)
            origin = next(iter(X for X in children 
                               if X.unitType == 'rep_origin'), None)
            payload = BaseUnit('')
            payload.children = [X for X in subunits if X != origin]
            unit = ReplicationUnit(name, origin = origin, payload = payload)
        elif unitType == 'transcription':
            subunits = BaseUnitFactory.createMultipleFromSequenceFeatures(
                            features, 'translation', qualifierKey, partMapper)
            promoter = next(iter(X for X in children 
                                 if X.unitType == 'promoter'), None)
            terminator = next(iter(X for X in children 
                                   if X.unitType == 'terminator'), None)
            RNA = BaseUnit('', unitType = 'transcript')
            RNA.children = subunits
            unit = TranscriptionUnit(name, promoter = promoter, RNA = RNA, 
                                     terminator = terminator)
        elif unitType == 'translation':
            RBS = next(iter(X for X in children if X.unitType == 'rbs'), None)
            CDS = next(iter(X for X in children if X.unitType == 'cds'), None)
            unit = TranslationUnit(name, RBS = RBS, CDS = CDS)
        else:
            unit = BaseUnit(name, unitType = unitType)
            unit.children = children
        
        if len(unit.name) == 0 and len(unit.children) > 0:
            unit.name = '-'.join(X.name for X in unit.children 
                                 if X is not None and len(X.name) > 0)
        
        return unit
    
    @staticmethod
    def createMultipleFromSequenceFeatures(features: list[SequenceFeature], 
                                           unitType: str, 
                                           qualifierKey: str = 'label', 
                                           partMapper: BasePartSearch = None) \
                                          -> list[BaseUnit]:
        """
        Group a series of sequence features into BaseUnit objects.

        Parameters
        ----------
        features : list[SequenceFeature]
            A list of SequenceFeature objects holding the subsequences and 
            annotations associated with a record in a sequence file.
        unitType : str
            A string indicating the type of the units to create.
        qualifierKey : str, optional
            The key of the qualifier associated with the features, used to 
            determine the name of each subunit.
            The default is "label".
        partMapper : BasePartSearch or NoneType, optional
            A BasePartSearch object providing the part searching service for 
            creating reference items, or None if no reference shall be created.
            The default is None.

        Returns
        -------
        list[BaseUnit]
            A list of new BaseUnit objects created from the given features.
        """
        units = [BaseUnitFactory.createFromSequenceFeature(X, unitType, 
                                                          qualifierKey, 
                                                          partMapper)
                 for X in features]
        features = [X for X, Y in zip(features, units) if Y is not None]
        units = [X for X in units if X is not None]
        reversedDirection = False
        startIndex = None
        validUnits = []
        for i, unit in enumerate(units):
            subunitType = unit.unitType
            if startIndex is not None:
                if (subunitType == 'terminator' and not reversedDirection or 
                    subunitType == 'promoter' and reversedDirection) \
                   and unitType == 'transcription' \
                   or \
                   (subunitType in ('3\'utr', 'cds') and not reversedDirection 
                    or subunitType in ('5\'utr', 'rbs') and reversedDirection)\
                   and unitType == 'translation':
                    # End of a unit
                    validUnits.append(BaseUnitFactory.
                                      createFromSequenceFeatures(
                                          features[startIndex : i + 1]
                                                  [::-1 if reversedDirection
                                                   else 1],
                                          unitType,
                                          qualifierKey = qualifierKey, 
                                          partMapper = partMapper))
                    startIndex = None
                    continue
                if (subunitType == 'promoter' and not reversedDirection or 
                    subunitType == 'terminator' and reversedDirection) \
                   and unitType == 'transcription' \
                   or \
                   (subunitType in ('5\'utr', 'rbs') and not reversedDirection 
                    or subunitType in ('3\'utr', 'cds') and reversedDirection)\
                   and unitType == 'translation':
                    # Beginning of another unit
                    # Force terminate the current (unterminated) unit
                    validUnits.append(BaseUnitFactory.
                                      createFromSequenceFeatures(
                                          features[startIndex : i]
                                                  [::-1 if reversedDirection
                                                   else 1],
                                          unitType,
                                          qualifierKey = qualifierKey, 
                                          partMapper = partMapper))
                    startIndex = None
            
            if subunitType == 'rep_origin' and unitType == 'replication':
                # Character of a replication unit
                validUnits.append(unit)
            elif startIndex is None and \
                 (subunitType in ('promoter', 'terminator') and \
                  unitType == 'transcription' or 
                  subunitType in ('5\'utr', 'rbs', 'cds', '3\'utr') and \
                  unitType == 'translation'):
                if subunitType in ('terminator', '3\'utr'):
                    if features[i].direction != '-':
                        # Inconsistent direction of the start feature
                        continue
                    reversedDirection = True
                else:
                    reversedDirection = False
                # Beginning of a new unit
                startIndex = i
        
        if startIndex is not None:
            # Terminate the last unterminated unit
            if unitType in ('transcription', 'translation'):
                validUnits.append(BaseUnitFactory.
                                  createFromSequenceFeatures(
                                      features[startIndex:]
                                              [::-1 if reversedDirection 
                                               else 1], 
                                      unitType,
                                      qualifierKey = qualifierKey, 
                                      partMapper = partMapper))
        
        return validUnits
