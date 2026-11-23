#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from infrastructure.database.StaticResource import ContextDB
from infrastructure.file.Metafile import BaseMetafile
from .Context import BaseContext
from .ContextException import ContextNotFoundException
from .ContextFactory import BaseContextFactory


class ContextReader:
    """Load source objects without triggering relationship maintenance."""
    metaFilename = 'meta.txt'

    unitFilename = 'unit.json'

    referenceFilename = 'reference.json'

    def __init__(self, database: ContextDB):
        """
        Initialize a ContextReader object.

        Parameters
        ----------
        database : ContextDB
            A database of genetic contexts.

        Returns
        -------
        None.
        """
        self.database = database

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
        if self.hasUnitFiles(dataDir):
            context = BaseContextFactory.createFromFile(contextType,
                                                        unitFilename,
                                                        referenceFilename)
            context.host = host
        else:
            context = BaseContext(ID, contextType, host)

        context.ID = ID
        context.name = metaInformation['name']

        return context

    def hasUnitFiles(self, directory: str) -> bool:
        return (os.path.isfile(os.path.join(directory, self.unitFilename))
                and os.path.isfile(os.path.join(directory, self.referenceFilename)))
