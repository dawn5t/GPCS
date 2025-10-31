#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 10:49:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.database.StaticResource import ContextDB
from infrastructure.file.Metafile import BaseMetafile
from .Context import BaseContext
from .ContextException import ContextNotFoundException
from .ContextFactory import BaseContextFactory
from .ContextRepresentation import ContextsPreview


class BaseContextRepository:
    """
    The base class of repositories for BaseContext.
    """
    metaFilename = 'meta.txt'
    unitFilename = 'unit.json'
    referenceFilename = 'reference.json'
    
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
    
    def preview(self, startIndex: int = 0, size: int = 100) -> ContextsPreview:
        """
        Preview a subset of genetic contexts in the database

        Returns
        -------
        ContextsPreview
            A ContextsPreview object holding the meta-information about 
            the specified subset of contexts.
        """
        IDs = self.database.idList()[startIndex : startIndex + size]
        names = [None] * len(IDs)
        types = [None] * len(IDs)
        hosts = [None] * len(IDs)
        for i, ID in enumerate(IDs):
            context = self.retrieveByID(ID)
            names[i] = context.name
            types[i] = context.contextType
            hosts[i] = context.host
        return ContextsPreview(IDs, names, types, hosts)
    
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
            Raised when the dataset of specified ID does not exist.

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
    
    def discard(self, ID: int):
        """
        Remove a BaseContext from database.

        Parameters
        ----------
        ID : int
            The identity of a protein.
        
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
