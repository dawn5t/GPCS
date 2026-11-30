#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:00:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from model.Catalog import CatalogOptions
from .ExperimentReader import ExperimentReader
from model.relationship.Maintenance import relationshipMutation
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
                size: int = 100,
                catalog: CatalogOptions | None = None) -> ExperimentsPreview:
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
        
        catalog : CatalogOptions or None, optional
            Additional criteria and ordering applied before pagination.
            None preserves the existing filter and ordering behavior.

        Returns
        -------
        ExperimentsPreview
            An ExperimentsPreview object holding the meta-information about 
            the specified subset of datasets.
        """
        matchedItems = []
        matchedCount = 0
        entries = self.database.metadataEntries()
        for ID in self.database.idList():
            metadata = entries[ID]
            metadata['ID'] = ID
            if catalog is not None and not catalog.matches(metadata):
                continue
            matched = filter is None or filter.matchAny(
                self.filterNames,
                ([ID], [metadata['name']], [metadata['date']],
                 [metadata['author']], [metadata['recordCount']],
                 list(metadata['contextIDs']), list(metadata['partIDs'])))
            if matched:
                matchedItems.append(metadata)
                matchedCount += 1
        if catalog is not None:
            matchedItems = catalog.order(matchedItems)
        matchedItems = matchedItems[startIndex:startIndex + size]
        return ExperimentsPreview([X['ID'] for X in matchedItems],
                                  [X['name'] for X in matchedItems],
                                  [X['date'] for X in matchedItems],
                                  [X['author'] for X in matchedItems],
                                  [X['recordCount'] for X in matchedItems],
                                  totalCount=matchedCount)

    def previewByEnvironment(self, environmentFilter: CompoundValueFilter, 
                             basicfilter: CompoundValueFilter = None, 
                             startIndex: int = 0, size: int = 100,
                             catalog: CatalogOptions | None = None) \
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

        catalog : CatalogOptions or None, optional
            Additional criteria and ordering applied before pagination.
            None preserves the existing filter and ordering behavior.

        Returns
        -------
        ExperimentsPreview
            An ExperimentsPreview object holding the meta-information about
            the specified subset of experiments.
        """
        candidates = self.preview(basicfilter, 0, self.database.count(), catalog=catalog)
        matched = []
        names = environmentFilter.names()
        for ID in candidates.IDs:
            item = self.retrieveByID(ID)
            conditionNames = list(item.getConditionNames())
            if any(name not in conditionNames for name in names):
                continue
            values = tuple([measure.value for measure in item.getConditions(name)]
                           for name in conditionNames)
            if environmentFilter.matchAny(conditionNames, values):
                matched.append(item)
        total = len(matched)
        page = matched[startIndex:startIndex + size]
        return ExperimentsPreview([item.ID for item in page],
                                  [item.name for item in page],
                                  [str(item.date) for item in page],
                                  [item.author for item in page],
                                  [len(item.records) for item in page], totalCount=total)

    @relationshipMutation("experiment")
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
    
    @relationshipMutation("experiment")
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
