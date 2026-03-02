#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 11:10:37 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import MethodDB
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from infrastructure.reference.ReferenceResolver import \
    DatabaseReferenceResolver
from model.method.MethodRepository import BaseMethodRepository
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Result import BaseQueryResult, Reference


class OperatingStepView:
    """
    The container class holding an operating step in a method.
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

class MethodView(BaseQueryResult):
    """
    The container class holding the method for an experiment.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', date: str = '', author: str = '',
                 operations: list[OperatingStepView] = None,
                 references: list[Reference] = None):
        """
        Initialize a Method object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the method.
            The default is 0.
        name : str, optional
            A string representing the name of the method. 
            The default is an empty string.
        date : str, optional
            A string representing the date of the method. 
            The default is an empty string.
        author : str, optional
            A string representing the author of the method. 
            The default is an empty string.
        operations : list[OperatingStepView] or NoneType, optional
            A list of OperatingStepView objects representing the operating 
            steps required by the method, or None if no known operations.
            The default is None.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to 
            the method, or None if no associated references.
            The default is None.
        """
        self.ID = ID
        self.name = name
        self.date = date
        self.author = author
        self.operations = operations
        self.references = references or list()

class MethodsView(BaseQueryResult):
    """
    The class holding the view of experimental methods.
    """
    def __init__(self, successful = False, message = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None, 
                 names: list[str] = None, dates: list[str] = None, 
                 authors: list[str] = None):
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

class MethodQuery:
    """
    The service class for querying experimental datasets.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a MethodQuery object.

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
        database = MethodDB(self.config.staticResource)
        self.repository = BaseMethodRepository(database)
    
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
             pagination: PaginationOption = None) -> MethodsView:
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
        MethodView
            A MethodView representing a view of the specified experiments.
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
        return MethodsView(True, pagination = paginationResult, 
                           IDs = preview.IDs, names = preview.names, 
                           dates = preview.dates, authors = preview.authors)
    
    def viewDetail(self, ID: int) -> MethodView:
        """
        View an experimental dataset in the database.

        Returns
        -------
        MethodView
            A MethodView representing a view of the specified context.
        """
        method = self.repository.retrieveByID(ID)
        operations = [OperatingStepView(X.name, X.description) 
                      for X in method.operation.steps]
        referenceResolver = DatabaseReferenceResolver(self.config.
                                                      referenceOption)
        references = [Reference(X.referenceType, X.ID, X.getNamespace(), 
                                referenceResolver.resolveURL(X)) 
                      for X in method.references]
        return MethodView(True, ID = ID, name = method.name, 
                          date = method.date, author = method.author, 
                          operations = operations, references = references)
