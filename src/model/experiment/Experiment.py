#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:23:33 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from model.environment.Environment import BaseEnvironment
from .ExperimentException import RecordIdDuplicatedException
from .Measurement import BaseMeasurement


class BaseExperiment:
    """
    The base class of experiment classes.
    """
    def __init__(self, ID: int, name: str = '', date: str = '', 
                 author: str = '', globalEnvironment: BaseEnvironment = None, 
                 methodID: int = None, references: ReferenceList = None):
        """
        Initialize a BaseExperiment object.

        Parameters
        ----------
        ID : int
            The identity of the experiment.
        name : str, optional
            The name of the experiment. The default is an empty string.
        date : str, optional
            The beginning date of the experiment. 
            The default is an empty string.
        author : str, optional
            The author's name of the experiment. 
            The default is an empty string.
        globalEnvironment : BaseEnvironment or NoneType, optional
            The global environmental condition (setup) of the experiment, 
            or None if no known global conditions.
            The default is None.
        methodID : int or NoneType, optional
            An integer representing the method associated with the experiment, 
            or None if no known method.
            The default is None.
        references : ReferenceList or NoneType, optional
            A list of references to the experiment, or None if no known 
            reference.
            The default is None.
        """
        self.ID = ID
        self.name = name
        self.date = date
        self.author = author
        self.globalEnvironment = globalEnvironment or BaseEnvironment()
        self.methodID = methodID
        self.records: list[BaseMeasurement] = list()
        self.references = references or ReferenceList()
    
    def addRecord(self, record: BaseMeasurement):
        """
        Append an experimental record.

        Parameters
        ----------
        record : BaseMeasurement
            An experimental record to append to the record list.

        Returns
        -------
        None.
        """
        if any(X.ID == record.ID for X in self.records):
            raise RecordIdDuplicatedException(self.ID, record.ID)
        self.records.append(record)
    
    def associatedContext(self) -> list[int]:
        """
        Get the identity of the contexts associated with the experiment.

        Returns
        -------
        list[int]
            The identity of all contexts associated with the experiment.
        """
        contextIDs = [X.gene.contextID for X in self.records 
                      if X.gene is not None]
        return sorted(set(contextIDs), key = lambda X: contextIDs.index(X))
    
    def associatedParts(self) -> list[int]:
        """
        Get the identity of the genetic parts associated with the experiment.

        Returns
        -------
        list[int]
            The identity of all genetic parts associated with the experiment.
        """
        partIDs = [Y for X in self.records if X.gene is not None 
                   for Y in X.gene.partIDs]
        return sorted(set(partIDs), key = lambda X: partIDs.index(X))
    
    def getRecords(self, attachingGlobalEnvironment: bool = False) -> \
                  list[BaseMeasurement]:
        """
        Get a copy of experimental records associated with the experiment.

        Parameters
        ----------
        attachingGlobalEnvironment : bool, optional
            Whether the global environment shall be merged into 
            the environment for individual record.
            The default is False.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects representing the copies of 
            all experimental records.
        """
        if not attachingGlobalEnvironment:
            return [X.clone() for X in self.records]
        
        records = []
        for record in self.records:
            record = record.clone()
            record.environment = \
                record.environment.update(self.globalEnvironment, 
                                          overwrite = False)
            records.append(record)
        return records
