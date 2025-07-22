#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:00:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.database.StaticResource import ExperimentDB
from infrastructure.file.Metafile import BaseMetafile
from .Experiment import BaseExperiment
from .ExperimentException import ExperimentNotFoundException


class BaseExperimentRepository:
    """
    The base class of repositories for BaseExperiment.
    """
    metaFilename = 'meta.txt'
    
    def __init__(self, database: ExperimentDB):
        """
        Initialize a BaseExperimentRepository object.

        Parameters
        ----------
        database : ExperimentDB
            A database of experiment datasets.

        Returns
        -------
        None.
        """
        self.database = database
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an experiment dataset of given identity already exists in 
        the database
        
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
    
    def retrieveAll(self) -> list[BaseExperiment]:
        """
        Retrieve all experiments from the database

        Returns
        -------
        list
            A list of BaseExperiment objects.
        """
        return [self.retrieveByID(X) for X in self.database.idList()]
    
    def retrieveByID(self, ID: int) -> BaseExperiment:
        """
        Retrieve an experiment dataset with given identity from database

        Parameters
        ----------
        ID : int
            The identity of an experiment dataset.
        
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
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'date', 'author'])
        
        experiment = BaseExperiment(ID, name = metaInformation['name'], 
                                    date = metaInformation['date'], 
                                    author = metaInformation['author'])
        return experiment
    
    def deposit(self, part: BaseExperiment) -> int:
        """
        Deposit a genetic part into the database

        Parameters
        ----------
        part : BaseExperiment
            An experiment dataset to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the experiment dataset.
        """
        ID = self.database.getAvailableIntID()
        if ID == 0:
            return 0
        
        dataDir = self.database.dataDirectory(ID)
        os.mkdir(dataDir)
        
        return ID
