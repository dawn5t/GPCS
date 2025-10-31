#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:00:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.database.StaticResource import ExperimentDB
from infrastructure.file.Metafile import BaseMetafile
from model.environment.EnvironmentFactory import BaseEnvironmentFactory
from .Experiment import BaseExperiment
from .ExperimentException import ExperimentNotFoundException
from .ExperimentRepresentation import ExperimentsPreview
from .GeneFactory import BaseGeneFactory
from .MeasurementFactory import BaseMeasurementFactory


class BaseExperimentRepository:
    """
    The base class of repositories for BaseExperiment.
    """
    metaFilename = 'meta.txt'
    geneFilename = 'gene.tsv'
    environmentFilename = 'environment.tsv'
    resultFilename = 'result.tsv'
    
    def __init__(self, database: ExperimentDB):
        """
        Initialize a BaseExperimentRepository object.

        Parameters
        ----------
        database : ExperimentDB
            A database of experimental datasets.

        Returns
        -------
        None.
        """
        self.database = database
    
    def count(self) -> int:
        """
        Count all genetic contexts in the database
        
        Returns
        -------
        int
            Total number of contexts in the database.
        """
        return self.database.count()
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an experimental dataset of given identity already exists 
        in the database
        
        Parameters
        ----------
        ID : int
            The identity of the experiment to search.
        
        Returns
        -------
        bool
            Whether the specified experiment exists.
        """
        return self.database.exists(ID)
    
    def preview(self, startIndex: int = 0, size: int = 100) \
               -> ExperimentsPreview:
        """
        Preview a subset of experimental datasets in the database

        Returns
        -------
        ExperimentsPreview
            An ExperimentsPreview object holding the meta-information about 
            the specified subset of datasets.
        """
        IDs = self.database.idList()[startIndex : startIndex + size]
        names = [None] * len(IDs)
        dates = [None] * len(IDs)
        authors = [None] * len(IDs)
        recordCounts = [None] * len(IDs)
        for i, ID in enumerate(IDs):
            experiment = self.retrieveByID(ID)
            names[i] = experiment.name
            dates[i] = experiment.date
            authors[i] = experiment.author
            recordCounts[i] = len(experiment.records)
        return ExperimentsPreview(IDs, names, dates, authors, recordCounts)
    
    def retrieveByID(self, ID: int) -> BaseExperiment:
        """
        Retrieve an experimental dataset with given identity from database

        Parameters
        ----------
        ID : int
            The identity of an experimental dataset.
        
        Raises
        ------
        ExperimentNotFoundException
            Raised when the dataset of specified ID does not exist.

        Returns
        -------
        BaseExperiment
            A BaseExperiment object containing the parameter space 
            for optimization.
        """
        if not self.exists(ID):
            raise ExperimentNotFoundException(ID)
        dataDir = self.database.dataDirectory(ID)
        
        # Read the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'date', 'author'])
        experiment = BaseExperiment(ID, name = metaInformation['name'], 
                                    date = metaInformation['date'], 
                                    author = metaInformation['author'])
        
        # Read the associated genes
        geneFilename = os.path.join(dataDir, self.geneFilename)
        geneMap = dict(enumerate(BaseGeneFactory.createFromFile(geneFilename)))
        
        # Read the associated environmental conditions
        environmentFilename = os.path.join(dataDir, self.environmentFilename)
        environmentMap = dict(enumerate(BaseEnvironmentFactory.
                                        createFromFile(environmentFilename)))
        
        # Read the meaurement results
        resultFilename = os.path.join(dataDir, self.resultFilename)
        experiment.records = {X.ID: X 
                              for X in 
                              BaseMeasurementFactory.createFromFile(
                                  resultFilename, geneMap, environmentMap)}
        
        return experiment
    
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
        ID = self.database.getAvailableIntID()
        if ID == 0:
            return 0
        
        dataDir = self.database.dataDirectory(ID)
        os.mkdir(dataDir)
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'name': experiment.name, 'date': experiment.date, 
                      'author': experiment.author})
        
        # Write the meaurement results
        resultFilename = os.path.join(dataDir, self.resultFilename)
        measurements = sorted(experiment.records, key = lambda X: X.ID)
        genes, environments = \
            BaseMeasurementFactory.dumpToDataFile(measurements, resultFilename)
        
        # Write the associated genes
        geneFilename = os.path.join(dataDir, self.geneFilename)
        BaseGeneFactory.dumpToDataFile(genes, geneFilename)
        
        # Write the associated environmental conditions
        environmentFilename = os.path.join(dataDir, self.environmentFilename)
        BaseEnvironmentFactory.dumpToDataFile(environments,environmentFilename)
        
        return ID
    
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
        for filename in (self.metaFilename, self.geneFilename, 
                         self.environmentFilename, self.resultFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        os.rmdir(dataDir)
