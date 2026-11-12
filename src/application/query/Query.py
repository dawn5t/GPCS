#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Mar  5 18:44:32 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.filter.ValueFilter import CompoundValueFilter
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from infrastructure.filter.FilteredQuery import BaseFilteredQuery
from infrastructure.reference.Reference import DatabaseReference
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceResolver import \
    DatabaseReferenceResolver
from .Filter import QueryFilter
from .Pagination import PaginationOption
from .Result import BaseQueryResult, Reference


class BaseQuery:
    """
    The base class for query services.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a BaseQuery object.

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
        self.repository : BaseFilteredQuery = None
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an item exists in the repository

        Parameters
        ----------
        ID : int
            Identity of an item.

        Returns
        -------
        bool
            True if the specified item exists, False otherwise.
        """
        raise NotImplementedError(BaseQuery.view)
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None) -> BaseQueryResult:
        """
        View the items in the database.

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
        BaseQueryResult
            A BaseQueryResult representing a view of the specified items.
        """
        raise NotImplementedError(BaseQuery.view)

    def viewDetail(self, ID: int) -> BaseQueryResult:
        """
        View the detail of an item in the database.

        Returns
        -------
        BaseQueryResult
            A BaseQueryResult representing a view of the specified item.
        """
        raise NotImplementedError(BaseQuery.viewDetail)
    
    def _parseFilters(self, filters: list[QueryFilter]) -> CompoundValueFilter:
        """
        Parse a combination filters into a compound value filter.

        Parameters
        ----------
        filters : list[QueryFilter]
            A list of QueryFilter objects representing the collection of 
            filters to combine (compose).

        Returns
        -------
        CompoundValueFilter
            A CompoundValueFilter object combined from the given filters.
        """
        availableFilters = self.repository.availableFilters()
        if not filters:
            return None
        if any(X.name not in availableFilters for X in filters):
            raise ValueError('Unsupported filter field.')
        return CompoundValueFilterFactory.createFromFilters(
                [(X.name, '=' if X.name in ('partID', 'contextID') and X.operator == '@' else X.operator,
                  self.repository.valueType(X.name)(X.value)) 
                 for X in filters])
    
    def _resolveReferences(self, references: ReferenceList) -> list[Reference]:
        """
        Resolve a collection of reference models into references.

        Parameters
        ----------
        references : ReferenceList
            A ReferenceList object representing a collection of references 
            retrieved from databases.

        Returns
        -------
        list[Reference]
            A list of Reference object representing the resolved references.
        """
        referenceResolver = DatabaseReferenceResolver(self.config.
                                                      referenceOption)
        return [Reference(X.referenceType, X.ID, namespace = X.namespace, 
                          database = X.database 
                                     if isinstance(X, DatabaseReference) 
                                     else '',
                          link = referenceResolver.resolveURL(X)) 
                for X in references]
