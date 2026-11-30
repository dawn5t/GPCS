#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 10:36:35 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from model.Catalog import CatalogOptions
from model.relationship.Maintenance import relationshipMutation
from infrastructure.database.StaticResource import MethodDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.filter.FilteredQuery import BaseFilteredQuery
from infrastructure.filter.ValueFilter import CompoundValueFilter
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.versioning.Datetime import Date
from .Method import BaseMethod
from .MethodException import MethodNotFoundException
from .MethodRepresentation import MethodsPreview
from .OperationFactory import BaseOperationFactory


class BaseMethodRepository(BaseFilteredQuery):
    """
    The base class of repositories for BaseMethod.
    """
    metaFilename = 'meta.txt'
    operationFilename = 'operation.md'
    referenceFilename = 'reference.json'
    filterNames = ['ID', 'name', 'date', 'author']
    filterTypeMap = {'ID': int, 'name': str, 'date': str, 'author': str}
    
    def __init__(self, database: MethodDB):
        """
        Initialize a BaseMethodRepository object.

        Parameters
        ----------
        database : MethodDB
            A database of experimental methods.

        Returns
        -------
        None.
        """
        self.database = database
    
    def count(self) -> int:
        """
        Count all experimental methods in the database
        
        Returns
        -------
        int
            Total number of methods in the database.
        """
        return self.database.count()
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an experimental method of given identity already exists 
        in the database
        
        Parameters
        ----------
        ID : int
            The identity of the method to search.
        
        Returns
        -------
        bool
            Whether the specified method exists.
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
                size: int = 100,
                catalog: CatalogOptions | None = None) -> MethodsPreview:
        """
        Preview a subset of experimental methods in the database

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
        MethodsPreview
            A MethodsPreview object holding the meta-information about 
            the specified subset of methods.
        """
        IDs = self.database.idList()
        currentIndex = 0
        matchedCount = 0
        matchedItems = []
        while currentIndex < len(IDs):
            ID = IDs[currentIndex]
            item = BaseMetafile(os.path.join(
                self.database.dataDirectory(ID), self.metaFilename)).get(
                    ['name', 'date', 'author'])
            item['ID'] = ID
            if filter is None:
                matched = True
            else:
                matched = filter.evaluate(self.filterNames, 
                                          (ID, item['name'], item['date'],
                                           item['author']))
            if matched and (catalog is None or catalog.matches(item)):
                matchedItems.append(item)
                matchedCount += 1
            currentIndex += 1
        
        if catalog is not None:
            matchedItems = catalog.order(matchedItems)
        matchedItems = matchedItems[startIndex:startIndex + size]
        return MethodsPreview([X['ID'] for X in matchedItems],
                              [X['name'] for X in matchedItems],
                              [X['date'] for X in matchedItems],
                              [X['author'] for X in matchedItems],
                              totalCount=matchedCount)
    
    def retrieveByID(self, ID: int) -> BaseMethod:
        """
        Retrieve an experimental method with given identity from database

        Parameters
        ----------
        ID : int
            The identity of an experimental method.
        
        Raises
        ------
        MethodNotFoundException
            Raised when the method of specified ID does not exist.

        Returns
        -------
        BaseMethod
            A BaseMethod object containing the parameter space 
            for optimization.
        """
        if not self.exists(ID):
            raise MethodNotFoundException(ID)
        dataDir = self.database.dataDirectory(ID)
        
        # Read the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'date', 'author'])
        
        # Read the operation
        operationFilename = os.path.join(dataDir, self.operationFilename)
        operation = BaseOperationFactory.createFromFile(operationFilename)
        
        # Read the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'r') as referenceFile:
            references = ReferenceList.fromJSON(referenceFile.read())
        
        return BaseMethod(ID, metaInformation['name'], operation, 
                          date = Date.fromString(metaInformation['date']), 
                          author = metaInformation['author'], 
                          references = references)
    
    @relationshipMutation("method")
    def deposit(self, method: BaseMethod) -> int:
        """
        Deposit a genetic part into the database

        Parameters
        ----------
        method : BaseMethod
            An experimental method to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the experimental method.
        """
        ID = method.ID
        if ID is None or ID <= 0:
            # Assign a new ID to the method
            ID = self.database.getAvailableIntID()
            method.ID = ID
        
        dataDir = self.database.dataDirectory(ID)
        if not os.path.exists(dataDir):
            os.mkdir(dataDir)
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'name': method.name, 'date': str(method.date), 
                      'author': method.author})
        
        # Write the operation
        operationFilename = os.path.join(dataDir, self.operationFilename)
        BaseOperationFactory.dumpToDataFile(method.operation,operationFilename)
        
        # Write the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'w') as referenceFile:
            referenceFile.write(method.references.toJSON())
        
        return ID
    
    @relationshipMutation("method")
    def discard(self, ID: int):
        """
        Remove a BaseMethod from database.

        Parameters
        ----------
        ID : int
            The identity of an experimental method.
        
        Raises
        ------
        MethodNotFoundException
            Raised when the method of specified ID does not exist.
        
        Returns
        -------
        None.
        """
        if not self.database.exists(ID):
            raise MethodNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        for filename in (self.metaFilename, self.operationFilename, 
                         self.referenceFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        os.rmdir(dataDir)
