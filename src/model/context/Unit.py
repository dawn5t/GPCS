#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:24:54 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList


class BaseUnit:
    """
    The container class for controller units in a genetic context.
    """
    def __init__(self, name: str, unitType: str = '', 
                 references: ReferenceList = None):
        """
        Initialize a BaseUnit object.

        Parameters
        ----------
        name : str
            The name of the unit.
        unitType : str, optional
            The type of the unit.
            The default is an empty string.
        references : ReferenceList or NoneType, optional
            A list of references to the unit, or None if no known reference.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.unitType = unitType
        self.references = references or ReferenceList()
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
               self.references == other.references and \
               self.children == other.children
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return {'name': self.name, 'unitType': self.unitType, 
                'references': self.references.toDict(), 
                'children': [None if X is None else X.toDict() 
                             for X in self.children]}

class BaseUnitIterator:
    """
    The iterator class for BaseUnit classes.
    """
    def __init__(self, root: BaseUnit):
        """
        Initialize a BaseUnitIterator object.

        Parameters
        ----------
        root : BaseUnit
            The root unit to start iteration from.

        Returns
        -------
        None.
        """
        self.stack = [root]
    
    def __iter__(self) -> "BaseUnitIterator":
        """
        Get the iterator for iterating child units.
        
        Returns
        -------
        BaseUnitIterator
            An BaseUnitIterator object for iterating child units.
        """
        return self
    
    def __next__(self) -> BaseUnit:
        """
        Get the next unit in the iteration, using depth-first search.
        
        Returns
        -------
        BaseUnit
            The next child unit in the hierarchy.
        
        Raises
        ------
        StopIteration
            If no more units are available.
        """
        if self.stack:
            current = self.stack.pop()
            if isinstance(current, BaseUnit):
                for child in current.children:
                    if child is not None:
                        self.stack.append(child)
                return current
        raise StopIteration

class ReplicationUnit(BaseUnit):
    """
    The container class for replicational units.
    """
    def __init__(self, name: str, references: ReferenceList = None, 
                 origin: BaseUnit = None, payload: BaseUnit = None):
        """
        Initialize a ReplicationUnit object.

        Parameters
        ----------
        name : str
            The name of the unit.
        references : ReferenceList or NoneType, optional
            A list of references to the unit, or None if no known reference.
            The default is None.
        origin : BaseUnit, optional
            The replication origin that initiates replication in the context.
            The default is None, i.e. the origin is not known.
        payload : BaseUnit, optional
            The genetic materials (payload) that is replicated in the context.
            The default is None, i.e. the payload does not exist or is unknown.

        Returns
        -------
        None.
        """
        super().__init__(name, 'replication', references)
        self.children = [origin, payload]

class TranscriptionUnit(BaseUnit):
    """
    The container class for transcriptional units.
    """
    def __init__(self, name: str, references: ReferenceList = None, 
                 promoter: BaseUnit = None, RNA: BaseUnit = None, 
                 terminator: BaseUnit = None):
        """
        Initialize a TranscriptionUnit object.

        Parameters
        ----------
        name : str
            The name of the unit.
        references : ReferenceList or NoneType, optional
            A list of references to the unit, or None if no known reference.
            The default is None.
        promoter: BaseUnit
            The promoter part that initiates transcription in the context.
            The default is None, i.e. the promoter is unknown.
        RNA: BaseUnit or NoneType, optional
            The RNA products (if any) in the context.
            The default is None, i.e. the RNA does not exist or is unknown.
        terminator: BaseUnit, optional
            The terminator part that terminates transcription in the context.
            The default is None, i.e. the terminator is unknown.

        Returns
        -------
        None.
        """
        super().__init__(name, 'transcription', references)
        self.children = [promoter, RNA, terminator]

class TranslationUnit(BaseUnit):
    """
    The container class for translational units.
    """
    def __init__(self, name: str, references: ReferenceList = None, 
                 RBS: BaseUnit = None, CDS: BaseUnit = None):
        """
        Initialize a TranslationUnit object.

        Parameters
        ----------
        name : str
            The name of the context.
        references : ReferenceList or NoneType, optional
            A list of references to the unit, or None if no known reference.
            The default is None.
        RBS: BaseUnit, optional
            The ribosome binding site (RBS) that initiates succeeding 
            translation of RNA products in the context.
            The default is None, i.e. the RBS is unknown.
        CDS: BaseUnit, optional
            The coding sequence (CDS) that encodes protein products 
            in the context.
            The default is None, i.e. the CDS is unknown.

        Returns
        -------
        None.
        """
        super().__init__(name, 'translation', references)
        self.children = [RBS, CDS]
