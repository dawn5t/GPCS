#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 10:49:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.relationship.Index import relationshipMutation
from infrastructure.database.StaticResource import ContextDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.filter.FilteredQuery import BaseFilteredQuery
from infrastructure.filter.ValueFilter import CompoundValueFilter
from infrastructure.search.Entity import BaseEntitySearch
from .Context import BaseContext
from .ContextException import ContextNotFoundException
from .ContextFactory import BaseContextFactory
from .ContextRepresentation import ContextsPreview
from .Unit import BaseUnitIterator


class BaseContextRepository(BaseEntitySearch, BaseFilteredQuery):
    """
    The base class of repositories for BaseContext.
    """
    metaFilename = 'meta.txt'
    unitFilename = 'unit.json'
    referenceFilename = 'reference.json'
    filterNames = ['ID', 'name', 'contextType', 'host', 'partID']
    filterTypeMap = {'ID': int, 'name': str, 'contextType': str, 'host': str, 
                     'partID': int}
    
    def __init__(self, database: ContextDB):
        """
        Initialize a BaseContextRepository object.

        Parameters
        ----------
        database : ContextDB
            A database of genetic contexts.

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
        Determine if a genetic context of given identity already exists in 
        the database
        
        Parameters
        ----------
        ID : int
            The identity of the context to search.
        
        Returns
        -------
        bool
            Whether the specified context exists.
        """
        return self.database.exists(ID)
    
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
                size: int = 100) -> ContextsPreview:
        """
        Preview a subset of genetic contexts in the database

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
        ContextsPreview
            A ContextsPreview object holding the meta-information about 
            the specified subset of contexts.
        """
        matchedItems = []
        matchedCount = 0
        for ID in self.database.idList():
            if filter is None and not startIndex <= matchedCount < startIndex + size:
                matchedCount += 1
                continue
            item = self.retrieveByID(ID)
            partIDs = [int(reference.ID)
                       for unit in (BaseUnitIterator(item.unit)
                                    if item.unit is not None else [])
                       for reference in unit.references
                       if reference.referenceType == 'internal'
                       and reference.namespace == 'part'] if (filter is not None
                       and 'partID' in filter.names()) else []
            matched = filter is None or filter.matchAny(
                self.filterNames,
                ([item.ID], [item.name], [item.contextType], [item.host], partIDs))
            if matched:
                if startIndex <= matchedCount < startIndex + size:
                    matchedItems.append(item)
                matchedCount += 1
        return ContextsPreview([X.ID for X in matchedItems],
                               [X.name for X in matchedItems],
                               [X.contextType for X in matchedItems],
                               [X.host for X in matchedItems],
                               totalCount=matchedCount)

    def retrieveByID(self, ID: int) -> BaseContext:
        """
        Retrieve a genetic context with given ID from database

        Parameters
        ----------
        ID : int
            The identity of a genetic context.
        
        Raises
        ------
        ContextNotFoundException
            Raised when the context of specified ID does not exist.

        Returns
        -------
        BaseContext
            A BaseContext object containing the parameter space 
            for optimization.
        """
        if not self.exists(ID):
            raise ContextNotFoundException(ID)
        
        # Read the metadata
        dataDir = self.database.dataDirectory(ID)
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['contextType', 'host', 'name'])
        contextType = metaInformation['contextType']
        host = metaInformation['host']
        
        # Read the component units and references
        unitFilename = os.path.join(dataDir, self.unitFilename)
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        if os.path.isfile(unitFilename) and \
           os.path.isfile(referenceFilename):
            context = BaseContextFactory.createFromFile(contextType,
                                                        unitFilename, 
                                                        referenceFilename)
            context.host = host
        else:
            context = BaseContext(ID, contextType, host)
        
        context.ID = ID
        context.name = metaInformation['name']
        
        return context
    
    @relationshipMutation
    def deposit(self, context: BaseContext) -> int:
        """
        Deposit a genetic context into the database

        Parameters
        ----------
        context : BaseContext
            A genetic context to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the context.
        """
        ID = context.ID
        if ID is None or ID <= 0:
            # Assign a new ID to the context
            ID = self.database.getAvailableIntID()
            context.ID = ID
        
        dataDir = self.database.dataDirectory(ID)
        if not self.database.exists(ID):
            os.mkdir(dataDir)
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'contextType': context.contextType, 
                      'host': context.host, 'name': context.name})
        
        # Write the component units and references
        if context.unit is not None:
            unitFilename = os.path.join(dataDir, self.unitFilename)
            referenceFilename = os.path.join(dataDir, self.referenceFilename)
            BaseContextFactory.dumpToDataFile(context, unitFilename, 
                                              referenceFilename)
        
        return ID
    
    @relationshipMutation
    def discard(self, ID: int):
        """
        Remove a BaseContext from database.

        Parameters
        ----------
        ID : int
            The identity of a context.
        
        Raises
        ------
        ContextNotFoundException
            Raised when the context of specified ID does not exist.
        
        Returns
        -------
        None.
        """
        if not self.database.exists(ID):
            raise ContextNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        for filename in \
            (self.metaFilename, self.unitFilename, self.referenceFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        os.rmdir(dataDir)
    
    def searchByName(self, name: str) -> list[int]:
        """
        Overrides BaseEntitySearch.searchByName().
        """
        IDs = []
        for ID in self.database.idList():
            filename = os.path.join(self.database.dataDirectory(ID), 
                                    self.metaFilename)
            if os.path.isfile(filename):
                metaFile = BaseMetafile(filename)
                if metaFile.get(['name'])['name'] == name:
                    IDs.append(ID)
        return IDs
