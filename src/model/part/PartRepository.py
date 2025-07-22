#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:16:25 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.database.StaticResource import PartDB
from infrastructure.file.Metafile import BaseMetafile
from .FunctionalityFactory import BaseFunctionalityFactory
from .Part import BasePart
from .PartException import PartNotFoundException


class BasePartRepository:
    """
    The base class of repositories for BasePart.
    """
    metaFilename = 'meta.txt'
    
    def __init__(self, database: PartDB):
        """
        Initialize a BasePartRepository object.

        Parameters
        ----------
        database : PartDB
            A database of genetic parts.

        Returns
        -------
        None.
        """
        self.database = database
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a genetic part of given identity already exists in 
        the database
        
        Parameters
        ----------
        ID : int
            The identity of the part to search.
        
        Returns
        -------
        bool
            Whether the specified part exists.
        """
        return self.database.exists(ID)
    
    def retrieveAll(self) -> list[BasePart]:
        """
        Retrieve all parts from the database

        Returns
        -------
        list
            A list of BasePart objects.
        """
        return [self.retrieveByID(X) for X in self.database.idList()]
    
    def retrieveByID(self, ID: int) -> BasePart:
        """
        Retrieve a genetic part with given ID from database

        Parameters
        ----------
        ID : int
            The identity of a genetic part.
        
        Raises
        ------
        PartNotFoundException
            Raised when the dataset of specified ID does not exist.

        Returns
        -------
        BasePart
            A BasePart object containing the parameter space 
            for optimization.
        """
        if not self.exists(ID):
            raise PartNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name','functionality','referenceID'])
        
        part = BasePart(ID, 
                        functionality = 
                        BaseFunctionalityFactory.
                        createFromName(metaInformation['functionality']), 
                        name = metaInformation['name'], 
                        referenceID = metaInformation['referenceID'])
        return part
    
    def deposit(self, part: BasePart) -> int:
        """
        Deposit a genetic part into the database

        Parameters
        ----------
        part : BasePart
            A genetic part to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the part.
        """
        ID = part.ID
        if ID is None or ID <= 0:
            # Assign a new ID to the part
            ID = self.database.getAvailableIntID()
            part.ID = ID
        
        dataDir = self.database.dataDirectory(ID)
        if not self.database.exists(ID):
            os.mkdir(dataDir)
        
        return ID
