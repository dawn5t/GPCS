#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug 16 16:39:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.XTSV import XtsvFile
from infrastructure.search.Entity import BaseEntitySearch
from .Experiment import BaseExperiment
from .ExperimentException import \
    ContextIdsNotFoundException, ContextNamesNotFoundException, \
    PartIdsNotFoundException, PartNamesNotFoundException
from .TabularMeasurementFactory import TabularMeasurementFactory


class BaseExperimentFactory:
    """
    The base class of factories for BaseExperiment.
    """
    def __init__(self):
        """
        Initialize a BaseExperimentFactory object.

        Returns
        -------
        None.
        """
        self.contextMapper = None
        self.partMapper = None
    
    def setContextMapper(self, mapper: BaseEntitySearch):
        """
        Set the searching service provider (mapper) for genetic contexts.

        Parameters
        ----------
        mapper : BaseEntitySearch
            A BaseEntitySearch object providing the context searching service.

        Returns
        -------
        None.
        """
        self.contextMapper = mapper
    
    def setPartMapper(self, mapper: BaseEntitySearch):
        """
        Set the searching service provider (mapper) for genetic parts.

        Parameters
        ----------
        mapper : BaseEntitySearch
            A BaseEntitySearch object providing the part searching service.

        Returns
        -------
        None.
        """
        self.partMapper = mapper
    
    def createFromXtsvFile(self, xtsvFilename: str, 
                           targetTableNames: list[str], 
                           conditionTableNames: list[str], 
                           partTableNames: list[str] = None, 
                           contextTableName: str = None, 
                           recordIdTableName: str = None) -> BaseExperiment:
        """
        Create a BaseExperiment object from an XTSV file.

        Parameters
        ----------
        xtsvFilename : str
            The path to an XTSV file.
        targetTableNames : list[str]
            The name of the tables containing measurement targets.
        conditionTableNames : list[str]
            The name of the tables containing experimental conditions.
        partTableNames : list[str] or NoneType, optional
            The name of the tables containing the identity of associated 
            genetic parts.
            The default is None, i.e. no identity information is available.
        contextTableName : str or NoneType, optional
            The name of the table containing the identity of associated 
            genetic contexts.
            The default is None, i.e. no identity information is available.
        recordIdTableName : str or NoneType, optional
            The name of the table containing the identity of each experimental  
            records.
            The default is None, i.e. no identity information is available.

        Returns
        -------
        BaseExperiment
            A BaseExperiment object holding the experimental records parsed 
            from the XTSV file.
        """
        file = XtsvFile(xtsvFilename)
        sections = file.parse()
        tables = [Y for X in sections for Y in X.tables]
        targetTables = [X for X in tables if X.name in targetTableNames]
        conditionTables = [X for X in tables if X.name in conditionTableNames]
        partIdTables = [next(iter(Y for Y in tables if Y.name == X), None) 
                        for X in partTableNames]
        contextIdTable = next(iter(X for X in tables 
                                   if X.name == contextTableName), None)
        recordIdTable = next(iter(X for X in tables 
                                  if X.name == recordIdTableName), None)
        records = \
            TabularMeasurementFactory.createFromXtsv(targetTables, 
                                                     conditionTables, 
                                                     partIdTables, 
                                                     contextIdTable, 
                                                     recordIdTable)
        
        # Check for the validity of associated contexts
        if self.contextMapper:
            # Convert context names to identities
            nonexistentNames = set()
            for record in records:
                if record.gene is None:
                    continue
                name = record.gene.contextID
                matchedIDs = self.contextMapper.searchByName(name)
                if len(matchedIDs) > 0:
                    record.gene.contextID = matchedIDs[0]
                else:
                    nonexistentNames.add(name)
            if len(nonexistentNames) > 0:
                raise ContextNamesNotFoundException(nonexistentNames)
        else:
            nonexistentIDs = set()
            for record in records:
                if record.gene is not None and \
                   not self.contextRepository.exists(record.gene.contextID):
                    nonexistentIDs.add(record.gene.contextID)
            if len(nonexistentIDs) > 0:
                raise ContextIdsNotFoundException(nonexistentIDs)
        
        # Check for the validity of associated parts
        if self.partMapper:
            # Convert part names to identities
            nonexistentNames = set()
            for record in records:
                if record.gene is None:
                    continue
                matchedIDs = [self.partMapper.searchByName(X) 
                              for X in record.gene.partIDs]
                if any(len(X) == 0 for X in matchedIDs):
                    nonexistentNames.update({X for X, Y in 
                                             zip(record.gene.partIDs, 
                                                 matchedIDs) if len(Y) == 0})
                else:
                    record.gene.partIDs = {X[0] for X in matchedIDs}
            if len(nonexistentNames) > 0:
                raise PartNamesNotFoundException(nonexistentNames)
        else:
            nonexistentIDs = set()
            for record in records:
                if record.gene is not None:
                    nonexistentIDs.update({X for X in record.gene.partIDs 
                                           if not 
                                           self.contextRepository.exists(X)})
            if len(nonexistentIDs) > 0:
                raise PartIdsNotFoundException(nonexistentIDs)
        
        experiment = BaseExperiment(0)
        experiment.records = {X.ID: X for X in records}
        return experiment
