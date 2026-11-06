#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:00:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from .ExperimentReader import ExperimentReader
from infrastructure.relationship.Index import relationshipMutation
from infrastructure.database.StaticResource import ExperimentDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.filter.FilteredQuery import BaseFilteredQuery
from infrastructure.filter.ValueFilter import CompoundValueFilter
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.versioning.Datetime import Date
from model.environment.EnvironmentCollectionFactory import \
    EnvironmentListFactory
from model.environment.EnvironmentFactory import BaseEnvironmentFactory
from model.quantity.MeasureCollection import MeasureList
from .Experiment import BaseExperiment
from .ExperimentException import ExperimentNotFoundException
from .ExperimentRepresentation import ExperimentsPreview
from .GeneCollectionFatory import GeneListFactory
from .MeasurementFactory import BaseMeasurementFactory


class BaseExperimentRepository(ExperimentReader, BaseFilteredQuery):
    """
    The base class of repositories for BaseExperiment.
    """
    filterNames = ['ID', 'name', 'date', 'author', 'recordCount', 
                   'contextID', 'partID']
    filterTypeMap = {'ID': int, 'name': str, 'date': str, 
                     'author': str, 'recordCount': int, 
                     'contextID': int, 'partID': int}
    
    def exists(self, ID: int) -> bool:
        """Determine whether this repository contains the requested entity."""
        return super().exists(ID)

    def retrieveByID(self, ID: int) -> BaseExperiment:
        """Retrieve an entity, raising its not-found exception when absent."""
        return super().retrieveByID(ID)

    def count(self) -> int:
        """
        Count all experimental datasets in the database
        
        Returns
        -------
        int
            Total number of experiments in the database.
        """
        return self.database.count()
    
    def availableFilters(self) -> list[str]:
        """
        Overrides BaseFilteredQuery.availableFilters().
        """
        return list(self.filterTypeMap.keys())
    
    def valueType(self, name: str) -> type:
        """
        Overrides BaseFilteredQuery.valueType().
        """
        return self.filterTypeMap.get(name, None)
    
    def preview(self, filter: CompoundValueFilter = None, startIndex: int = 0, 
                size: int = 100) -> ExperimentsPreview:
        """
        Preview a subset of experimental datasets in the database

        Parameters
        ----------
        filter : CompoundValueFilter or NoneType, optional
            A CompoundValueFilter object holding the filtering criteria, or 
            None if no filtering.
            The default is None.
        startIndex : int, optional
            The index of the first matched item to include.
            The default is 0, i.e. including from the first matched item.
        size : int, optional
            The size of each page. The default is 100.
        
        Returns
        -------
        ExperimentsPreview
            An ExperimentsPreview object holding the meta-information about 
            the specified subset of datasets.
        """
        matchedItems = []
        matchedCount = 0
        for ID in self.database.idList():
            if filter is None and not startIndex <= matchedCount < startIndex + size:
                matchedCount += 1
                continue
            metadata = self.database.metadata(ID)
            matched = filter is None or filter.matchAny(
                self.filterNames,
                ([ID], [metadata['name']], [metadata['date']],
                 [metadata['author']], [metadata['recordCount']],
                 list(metadata['contextIDs']), list(metadata['partIDs'])))
            if matched:
                if startIndex <= matchedCount < startIndex + size:
                    metadata['ID'] = ID
                    matchedItems.append(metadata)
                matchedCount += 1
        return ExperimentsPreview([X['ID'] for X in matchedItems],
                                  [X['name'] for X in matchedItems],
                                  [X['date'] for X in matchedItems],
                                  [X['author'] for X in matchedItems],
                                  [X['recordCount'] for X in matchedItems],
                                  totalCount=matchedCount)

    def previewByEnvironment(self, environmentFilter: CompoundValueFilter, 
                             basicfilter: CompoundValueFilter = None, 
                             startIndex: int = 0, size: int = 100) \
                            -> ExperimentsPreview:
        """
        Preview a subset of experiments with environmental condition filtering.

        Parameters
        ----------
        environmentFilter : CompoundValueFilter
            A CompoundValueFilter object holding the filtering criteria for 
            environmental conditions.
        basicfilter : CompoundValueFilter or NoneType, optional
            A CompoundValueFilter object holding the filtering criteria for 
            basic information (meta-information), or None if no filtering.
            The default is None.
        startIndex : int, optional
            The index of the first matched item to include.
            The default is 0, i.e. including from the first matched item.
        size : int, optional
            The size of each page. The default is 100.

        Returns
        -------
        ExperimentsPreview
            An ExperimentsPreview object holding the meta-information about
            the specified subset of experiments.
        """
        IDs = self.database.idList()
        currentIndex = 0
        matchedCount = 0
        matchedItems = []

        filterNames = environmentFilter.names()
        while len(matchedItems) < size and currentIndex < len(IDs):
            item = self.retrieveByID(IDs[currentIndex])
            currentIndex += 1
            
            conditionNames = item.getConditionNames()
            if any(X not in conditionNames for X in filterNames):
                continue
            
            conditionMeasures = tuple([X.value for X in item.getConditions(Y)] 
                                      for Y in conditionNames)
            matched = environmentFilter.matchAny(conditionNames, 
                                                 conditionMeasures)
            
            if matched and basicfilter is not None:
                matched &= basicfilter.evaluate(self.filterNames, 
                                                (item.ID, item.name, 
                                                 str(item.date), item.author, 
                                                 len(item.records), 
                                                 (X.gene.contextID 
                                                  for X in item.records 
                                                  if X.gene is not None), 
                                                 (Y 
                                                  for X in item.records 
                                                  if X.gene is not None
                                                  for Y in X.gene.partIDs)))
            
            if matched:
                if matchedCount >= startIndex:
                    matchedItems.append(item)
                matchedCount += 1

        return ExperimentsPreview([X.ID for X in matchedItems], 
                                  [X.name for X in matchedItems], 
                                  [str(X.date) for X in matchedItems], 
                                  [X.author for X in matchedItems], 
                                  [len(X.records) for X in matchedItems])
    
    @relationshipMutation
    def deposit(self, experiment: BaseExperiment) -> int:
        """
        Deposit a genetic part into the database

        Parameters
        ----------
        experiment : BaseExperiment
            An experimental dataset to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the experimental dataset.
        """
        ID = experiment.ID
        if ID is None or ID <= 0:
            # Assign a new ID to the experiment
            ID = self.database.getAvailableIntID()
            experiment.ID = ID
        
        dataDir = self.database.dataDirectory(ID)
        if not self.database.exists(ID):
            os.mkdir(dataDir)
        
        # Write the metadata
        metadata = {'name': experiment.name, 'date': str(experiment.date), 
                    'author': experiment.author, 
                    'methodID': experiment.methodID or ''}
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put(metadata)
        
        # Write the meaurement results
        resultFilename = os.path.join(dataDir, self.resultFilename)
        measures, genes, environments = \
            BaseMeasurementFactory.dumpToFile(experiment.records, 
                                              resultFilename)
        
        # Write the details about measured quantities
        measureFilename = os.path.join(dataDir, self.measureFilename)
        with open(measureFilename, 'w') as measureFile:
            measureFile.write(MeasureList(measures).toJSON())
        
        # Write the associated genes
        geneFilename = os.path.join(dataDir, self.geneFilename)
        GeneListFactory.dumpToFile(genes, geneFilename)
        
        # Write the associated environmental conditions
        environmentFilename = os.path.join(dataDir, self.environmentFilename)
        EnvironmentListFactory.dumpToWideTableFile(environments, 
                                                   environmentFilename)
        
        # Write the global environmental conditions
        globalFilename = os.path.join(dataDir, 
                                           self.globalEnvironmentFilename)
        BaseEnvironmentFactory.dumpToLongTableFile(experiment.
                                                   globalEnvironment, 
                                                   globalFilename)
        
        # Write the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'w') as referenceFile:
            referenceFile.write(experiment.references.toJSON())
        
        # Update the database index
        metadata['recordCount'] = len(experiment.records)
        metadata['contextIDs'] = list(set(X.gene.contextID 
                                          for X in experiment.records 
                                          if X.gene is not None))
        metadata['partIDs'] = list(set(Y 
                                       for X in experiment.records 
                                       if X.gene is not None
                                       for Y in X.gene.partIDs))
        self.database.setMetadata(ID, metadata)
        
        return ID
    
    @relationshipMutation
    def discard(self, ID: int):
        """
        Remove a BaseExperiment from database.

        Parameters
        ----------
        ID : int
            The identity of an experimental dataset.
        
        Raises
        ------
        ExperimentNotFoundException
            Raised when the experiment of specified ID does not exist.
        
        Returns
        -------
        None.
        """
        if not self.database.exists(ID):
            raise ExperimentNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        for filename in \
            (self.metaFilename, self.geneFilename, self.environmentFilename, 
             self.globalEnvironmentFilename, self.measureFilename, 
             self.resultFilename, self.referenceFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        os.rmdir(dataDir)
        
        # Update the database index
        self.database.deleteMetadata(ID)
    
    def rebuildIndex(self):
        """
        Rebuild the index of the database.

        Returns
        -------
        None.
        """
        self.database.clearMetadata()
        for ID in self.database.idList():
            item = self.retrieveByID(ID)
            metadata = {
                'name': item.name, 
                'date': str(item.date), 
                'author': item.author, 
                'methodID': item.methodID, 
                'recordCount': len(item.records), 
                'contextIDs': 
                    list(set(X.gene.contextID 
                             for X in item.records if X.gene is not None)),
                'partIDs': 
                    list(set(Y 
                             for X in item.records if X.gene is not None
                             for Y in X.gene.partIDs))
            }
            self.database.setMetadata(ID, metadata)
