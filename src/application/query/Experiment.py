#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 19:31:44 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExperimentDB
from model.experiment.ExperimentRepository import BaseExperimentRepository
from .Result import BaseQueryResult, Measure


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

class RecordView(BaseQueryResult):
    """
    The class holding the view of a record in an experimental dataset.
    """
    def __init__(self, ID: str, name: str, value: float, unit: str = '', 
                 contextID: int = None, partIDs: list[int] = None, 
                 environment: list[Measure] = None):
        """
        Initialize a RecordView object.

        Parameters
        ----------
        ID : str
            The identity of a record in the dataset.
        name : str
            The name of a measured quantity.
        value : float
            The value of a measured quantity.
        unit : str, optional
            The unit of a measured quantity. The default is an empty string.
        contextID : int or NoneType, optional
            The identity of the genetic context associated with the record, 
            or NoneType if no known genetic context.
            The default is None.
        partIDs : list[int] or NoneType, optional
            The identity of the genetic parts associated with the record, 
            or NoneType if no known genetic parts.
            The default is None.
        environment : list[Measure] or NoneType, optional
            A list of Measure objects representing the environmental 
            conditions under which the measurement was taken, or None if no 
            associated environmental conditions.
            The default is None.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.name = name
        self.value = value
        self.unit = unit
        self.contextID = contextID
        self.partIDs = partIDs
        self.environment = environment
        
class ExperimentView(BaseQueryResult):
    """
    The class holding the view of a single experimental dataset.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', date: str = '', 
                 author: str = '', records: list[RecordView] = None):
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
        ID : int, optional
            An integer representing the identity of the experiment.
            The default is 0.
        name : str, optional
            A string representing the name of the experiment. 
            The default is an empty string.
        date : str, optional
            A string representing the date of the experiment. 
            The default is an empty string.
        author : str, optional
            A string representing the author of the experiment. 
            The default is an empty string.
        records : list[RecordView] or NoneType, optional
            A list of RecordView objects containing the records in the dataset,
            or None if no associated record.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID
        self.name = name
        self.date = date
        self.author = author
        self.records = records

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
    
    def viewDetail(self, ID: int) -> ExperimentView:
        """
        View an experimental dataset in the database.

        Returns
        -------
        ExperimentView
            An ExperimentView representing a view of the specified context.
        """
        experiment = self.repository.retrieveByID(ID)
        records = [RecordView(ID, X.result.name, X.result.value, 
                              X.result.unit, 
                              None if X.gene is None else X.gene.contextID, 
                              [] if X.gene is None else X.gene.partIDs, 
                              [Measure(Y.name, Y.value, Y.unit) 
                               for Y in X.environment]) 
                   for ID, X in experiment.records.items()]
        return ExperimentView(True, ID = ID, name = experiment.name, 
                              date = experiment.date, 
                              author = experiment.author, 
                              records = records)
