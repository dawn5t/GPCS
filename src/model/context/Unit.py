#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:24:54 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseUnit:
    """
    The container class for controller units in a genetic context.
    """
    def __init__(self, name: str, unitType: str = '', referenceID: str = ''):
        """
        Initialize a BaseUnit object.

        Parameters
        ----------
        name : str
            The name of the unit.
        unitType : str, optional
            The type of the unit.
            The default is an empty string.
        referenceID : str, optional
            The reference identity of the unit.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.name = name
        self.unitType = unitType
        self.referenceID = referenceID
        self.children: list[BaseUnit] = list()
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseUnit
            A BaseUnit object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.name == other.name and \
               self.unitType == other.unitType and \
               self.referenceID == other.referenceID and \
               self.children == other.children
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BaseContext object.

        Returns
        -------
        BaseContext
            A BaseContext object constructed from the given dictionary.
        """
        newObject = ClassType(classData['name'], 
                              classData.get('unitType', ''), 
                              classData.get('referenceID', ''))
        children = classData.get('children', [])
        if len(children) > 0:
            newObject.children = [None if X is None else BaseUnit.fromDict(X) 
                                  for X in children]
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'name': self.name, 'unitType': self.unitType, 
                'referenceID': self.referenceID, 
                'children': [None if X is None else X.toDict() 
                             for X in self.children]}

class TranscriptionUnit(BaseUnit):
    """
    The container class for transcriptional units.
    """
    def __init__(self, name: str, promoter: BaseUnit, terminator: BaseUnit, 
                 RNA: BaseUnit = None,  referenceID: str = ''):
        """
        Initialize a TranscriptionUnit object.

        Parameters
        ----------
        name : str
            The name of the unit.
        promoter: BaseUnit
            The promoter part that initiates transcription in the context.
        terminator: BaseUnit
            The terminator part that terminates transcription in the context.
        RNA: BaseUnit or NoneType, optional
            The RNA products (if any) in the context.
            The default is None, i.e. the RNA does not exist or is not known.
        referenceID : str, optional
            The reference identity of the context.
            The default is an empty string.

        Returns
        -------
        None.
        """
        super().__init__(name, 'transcription', referenceID)
        self.children = [promoter, RNA, terminator]
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a TranscriptionUnit object.

        Returns
        -------
        TranscriptionUnit
            A TranscriptionUnit object constructed from the given dictionary.
        """
        newObject = ClassType(classData['name'], 
                              BaseUnit.fromDict(classData['children'][0]), 
                              BaseUnit.fromDict(classData['children'][-1]))
        if len(classData['children']) > 2:
            RNA = classData['children'][1]
            if RNA is not None and RNA['unitType'] == 'translation':
                newObject.children[1] = TranslationUnit.fromDict(RNA)
            else:
                newObject.children[1] = BaseUnit.fromDict(RNA)
        if 'referenceID' in classData:
            newObject.referenceID = classData['referenceID']
        
        return newObject

class TranslationUnit(BaseUnit):
    """
    The container class for translational units.
    """
    def __init__(self, name: str, CDS: BaseUnit, RBS: BaseUnit = None, 
                 referenceID: str = ''):
        """
        Initialize a TranslationUnit object.

        Parameters
        ----------
        name : str
            The name of the context.
        CDS: BaseUnit
            The coding sequence (CDS) that encodes protein products 
            in the context.
        RBS: BaseUnit, optional
            The ribosome binding site (RBS) that initiates succeeding 
            translation of RNA products in the context.
            The default is None, i.e. the RBS is not known.
        referenceID : str, optional
            The reference identity of the context.
            The default is an empty string.

        Returns
        -------
        None.
        """
        super().__init__(name, 'translation', referenceID)
        self.children = [RBS, CDS]
    
    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a TranslationUnit object.

        Returns
        -------
        TranslationUnit
            A TranslationUnit object constructed from the given dictionary.
        """
        newObject = ClassType(classData['name'], 
                              BaseUnit.fromDict(classData['children'][-1]))
        if len(classData['children']) > 1:
            CDS = classData['children'][0]
            if CDS is not None:
                newObject.children[0] = BaseUnit.fromDict(CDS)
        if 'referenceID' in classData:
            newObject.referenceID = classData['referenceID']
        
        return newObject
