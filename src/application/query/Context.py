#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 19:41:37 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ContextDB
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from infrastructure.reference.ReferenceResolver import \
    DatabaseReferenceResolver
from model.context.ContextRepository import BaseContextRepository
from model.context.Unit import BaseUnit
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Result import BaseQueryResult, Reference


class ContextsView(BaseQueryResult):
    """
    The class holding the view of genetic contexts.
    """
    def __init__(self, successful = False, message = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None,
                 names: list[str] = None, types: list[str] = None, 
                 hosts: list[str] = None):
        """
        Initialize a ContextView object.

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
            A list of integers representing the identity of each context.
            The default is None, i.e. no matched context in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each context. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        types : list[str] or NoneType, optional
            A list of strings representing the type of each context. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        hosts : list[str] or NoneType, optional
            A list of strings representing the host species of each context. 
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
        self.types = types
        self.hosts = hosts

class UnitView:
    """
    The class holding the view of a genetic unit in a context.
    """
    def __init__(self, name: str, unitType: str, 
                 subunits: list['UnitView'] = None,
                 references: list[Reference] = None):
        """
        Initialize a UnitView object.

        Parameters
        ----------
        name : str
            A string representing the name of the context.
        unitType : str
            The type of the unit.
        subunits : list[UnitView] or NoneType, optional
            A list of UnitView objects representing the child unit belonging 
            to the unit, or None if no child unit.
            The default is None.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the unit, 
            or None if no associated references.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.unitType = unitType
        self.subunits = subunits or list()
        self.references = references or list()

class ContextView(BaseQueryResult):
    """
    The class holding the view of a single genetic context.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', contextType: str = '', 
                 host: str = '', unit: UnitView = None, 
                 references: list[Reference] = None):
        """
        Initialize a ContextView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the context.
            The default is 0.
        name : str, optional
            A string representing the name of the context. 
            The default is an empty string.
        contextType : str, optional
            A string representing the type of the context. 
            The default is an empty string.
        host : str, optional
            A string representing the host species of the context. 
            The default is an empty string.
        unit: UnitView or NoneType, optional
            A UnitView object representing the genetic unit associated with 
            the context, or None if no associated unit.
            The default is None.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to 
            the context, or None if no associated references.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID
        self.name = name
        self.contextType = contextType
        self.host = host
        self.unit = unit
        self.references = references

class ContextQuery:
    """
    The service class for querying genetic contexts.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a ContextQuery object.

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
        database = ContextDB(self.config.staticResource)
        self.repository = BaseContextRepository(database)
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a context of specified ID exists in the repository

        Parameters
        ----------
        ID : int
            Identity of a context.

        Returns
        -------
        bool
            True if the specified context exists, False otherwise.
        """
        return self.repository.exists(ID)
    
    def getUnit(self, unit: BaseUnit) -> UnitView:
        """
        Assemble a UnitView object from a genetic unit model.

        Parameters
        ----------
        unit : BaseUnit
            A BaseUnit object representing a genetic unit.

        Returns
        -------
        UnitView
            A UnitView object holding the information about the unit.
        """
        referenceResolver = DatabaseReferenceResolver(self.config.
                                                      referenceOption)
        return UnitView(unit.name, unit.unitType, 
                        [self.getUnit(X) 
                         for X in unit.children if X is not None], 
                        [Reference(X.referenceType, X.ID, X.getNamespace(), 
                                   referenceResolver.resolveURL(X)) 
                         for X in unit.references])
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None) -> ContextsView:
        """
        View the contexts in the database.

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
        ContextView
            A ContextsView representing a view of the specified contexts.
        """
        if pagination is None:
            pagination = PaginationOption()
        
        if filters is not None:
            filters = CompoundValueFilterFactory.createFromFilters(
                                                [(X.name, X.operator, X.value) 
                                                 for X in filters])
            
        preview = self.repository.preview(filters, pagination.start(),
                                          pagination.size)
        
        paginationResult = \
            PaginationResult.fromOptionAndResult(pagination, preview.IDs, 
                                                 self.repository.count())
        return ContextsView(True, pagination = paginationResult, 
                            IDs = preview.IDs, names = preview.names,  
                            types = preview.types, hosts = preview.hosts)

    def viewDetail(self, ID: int) -> ContextView:
        """
        View a context in the database.

        Returns
        -------
        ContextView
            A ContextView representing a view of the specified context.
        """
        context = self.repository.retrieveByID(ID)
        referenceResolver = DatabaseReferenceResolver(self.config.
                                                      referenceOption)
        references = [Reference(X.referenceType, X.ID, X.getNamespace(), 
                                referenceResolver.resolveURL(X)) 
                      for X in context.references]
        return ContextView(True, ID = ID, name = context.name, 
                           contextType = context.contextType, 
                           host = context.host, 
                           unit = None if context.unit is None 
                                  else self.getUnit(context.unit), 
                           references = references)
