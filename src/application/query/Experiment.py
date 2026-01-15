#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 19:31:44 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExperimentDB
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from infrastructure.reference.ReferenceResolver import \
    DatabaseReferenceResolver
from model.experiment.ExperimentRepository import BaseExperimentRepository
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Result import BaseQueryResult, Measure, Reference


class ExperimentsView(BaseQueryResult):
    """
    The class holding the view of experimental datasets.
    """
    def __init__(self, successful = False, message = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None, 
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
        pagination : PaginationResult or NoneType, optional
            A PaginationResult object holding the result of pagination, or 
            None if the query failed.
            The default is None.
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
        self.pagination = pagination
        self.IDs = IDs
        self.names = names
        self.dates = dates
        self.authors = authors
        self.recordCounts = recordCounts

class OperationView:
    """
    The container class holding an operational step in a method.
    """
    def __init__(self, name: str, description: str):
        """
        Initialize an Operation object.
        
        Parameters
        ----------
        name : str, optional
            A string representing the name of the operation. 
        description : str, optional
            A string representing the descriptive text of the operation. 
        """
        self.name = name
        self.description = description

class MethodView:
    """
    The container class holding the method for an experiment.
    """
    def __init__(self, name: str, date: str = '', author: str = '', 
                 operations: list[OperationView] = None):
        """
        Initialize a Method object.

        Parameters
        ----------
        name : str, optional
            A string representing the name of the method. 
            The default is an empty string.
        date : str, optional
            A string representing the date of the method. 
            The default is an empty string.
        author : str, optional
            A string representing the author of the method. 
            The default is an empty string.
        operations : list[OperationView] or NoneType, optional
            A list of OperationView objects representing the operational steps 
            required by the method, or None if no knwon operations.
            The default is None.
        """
        self.name = name
        self.date = date
        self.author = author
        self.operations = operations

class RecordView(BaseQueryResult):
    """
    The class holding the view of a record in an experimental dataset.
    """
    def __init__(self, ID: str, name: str, value: float, unit: str = '', 
                 sampleID: str = '', contextID: int = None, 
                 partIDs: list[int] = None, environment: list[Measure] = None):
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
        sampleID : str, optional
            The identity of the sample associated with the record.
            The default is an empty string.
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
        self.sampleID = sampleID
        self.contextID = contextID
        self.partIDs = partIDs
        self.environment = environment
        
class ExperimentView(BaseQueryResult):
    """
    The class holding the view of a single experimental dataset.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', date: str = '', 
                 author: str = '', globalEnvironment: list[Measure] = None, 
                 method: MethodView = None, records: list[RecordView] = None, 
                 references: list[Reference] = None):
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
        globalEnvironment : list[Measure] or NoneType, optional
            A list of Measure objects representing the global environmental 
            conditions under which the experiment was performed, or None if no 
            associated global conditions.
            The default is None.
        method : MethodView or NoneType, optional
            A MethodView object containing the method of the experiment,
            or None if no associated method.
            The default is None.
        records : list[RecordView] or NoneType, optional
            A list of RecordView objects containing the records in the dataset,
            or None if no associated record.
            The default is None.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the part, 
            or None if no associated references.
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
        self.globalEnvironment = globalEnvironment
        self.method = method
        self.records = records
        self.references = references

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
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None) -> ExperimentsView:
        """
        View the experiments in the database.

        Parameters
        ----------
        filters : list[QueryFilter] or NoneType, optional
            A list of QueryFilter objects specifying the filtering criteria to 
            apply, or None if no filtering.
            The default is None.
        pagination: PaginationOption or NoneType, optional
            A PaginationOption object specifying the partial result to show, 
            or None if the default pagination shall be use.
            The default is None.
        
        Returns
        -------
        ExperimentView
            An ExperimentView representing a view of the specified experiments.
        """
        if pagination is None:
            pagination = PaginationOption()
        
        if filters is not None:
            availableFilters = self.repository.availabelFilters()
            filters = CompoundValueFilterFactory.createFromFilters(
                [(X.name, X.operator, 
                  self.repository.valueType(X.name)(X.value)) 
                 for X in filters if X.name in availableFilters])
        
        preview = self.repository.preview(filters, pagination.start(),
                                          pagination.size)
        
        paginationResult = \
            PaginationResult.fromOptionAndResult(pagination, preview.IDs, 
                                                 self.repository.count())
        return ExperimentsView(True, pagination = paginationResult, 
                               IDs = preview.IDs, names = preview.names, 
                               dates = preview.dates, 
                               authors = preview.authors, 
                               recordCounts = preview.recordCounts)
    
    def viewDetail(self, ID: int) -> ExperimentView:
        """
        View an experimental dataset in the database.

        Returns
        -------
        ExperimentView
            An ExperimentView representing a view of the specified context.
        """
        experiment = self.repository.retrieveByID(ID)
        globalEnvironment = [Measure(X.name, X.value, X.unit) 
                             for X in experiment.globalEnvironment]
        method = MethodView(experiment.method.name, experiment.method.date, 
                            experiment.method.author, 
                            [OperationView(X.name, X.description) 
                             for X in experiment.method.operations])
        records = [RecordView(ID, X.result.name, X.result.value, 
                              X.result.unit, X.sampleID, 
                              None if X.gene is None else X.gene.contextID, 
                              [] if X.gene is None else sorted(X.gene.partIDs),
                              [Measure(Y.name, Y.value, Y.unit) 
                               for Y in X.environment]) 
                   for ID, X in experiment.records.items()]
        records = sorted(records, key = lambda X: str(X.sampleID))
        referenceResolver = DatabaseReferenceResolver(self.config.
                                                      referenceOption)
        references = [Reference(X.referenceType, X.ID, X.getNamespace(), 
                                referenceResolver.resolveURL(X)) 
                      for X in experiment.references]
        return ExperimentView(True, ID = ID, name = experiment.name, 
                              date = experiment.date, 
                              author = experiment.author, 
                              globalEnvironment = globalEnvironment, 
                              method = method, records = records, 
                              references = references)
