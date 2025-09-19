#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 19:31:44 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExperimentDB
from model.experiment.ExperimentRepository import BaseExperimentRepository
from .Result import BaseQueryResult


class ExperimentsView(BaseQueryResult):
    """
    The class holding the view of experimental datasets.
    """
    def __init__(self, successful = False, message = '', IDs: list[int] = None,
                 names: list[str] = None, dates: list[str] = None, 
                 authors: list[str] = None, recordCounts: list[int] = None):
        """
        Initialize an ExperimentView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        IDs : list[int] or NoneType, optional
            A list of integers representing the identity of each experiment.
            The default is None, i.e. no matched experiment in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each experiment. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        dates : list[str] or NoneType, optional
            A list of strings representing the date of each experiment. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        authors : list[str] or NoneType, optional
            A list of strings representing the author of each experiment. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        recordCounts : list[int] or NoneType, optional
            A list of integers representing the number of records in each 
            experiment. The length of the list equals to the length of **IDs**.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.IDs = IDs
        self.names = names
        self.dates = dates
        self.authors = authors
        self.recordCounts = recordCounts

class ExperimentQuery:
    """
    The service class for querying experimental datasets.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize an ExperimentQuery object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        self.config = config or BaseServiceConfig()
        database = ExperimentDB(self.config.staticResource)
        self.repository = BaseExperimentRepository(database)
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an experiment of specified ID exists in the repository

        Parameters
        ----------
        ID : int
            Identity of an experiment.

        Returns
        -------
        bool
            True if the specified experiment exists, False otherwise.
        """
        return self.repository.exists(ID)
    
    def view(self) -> ExperimentsView:
        """
        View the experiments in the database.

        Returns
        -------
        ExperimentView
            An ExperimentView representing a view of the specified experiments.
        """
        experiments = self.repository.retrieveAll()
        return ExperimentsView(True, IDs = [X.ID for X in experiments], 
                               names = [X.name for X in experiments], 
                               dates = [X.date for X in experiments], 
                               authors = [X.author for X in experiments], 
                               recordCounts = 
                               [len(X.records) for X in experiments])
