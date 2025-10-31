#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:16:25 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.database.StaticResource import PartDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.reference.ReferenceCollection import ReferenceList
from .FunctionalityFactory import BaseFunctionalityFactory
from .SequenceFactory import PartSequenceFactory
from .Part import BasePart
from .PartException import PartNotFoundException
from .PartRepresentation import PartsPreview


class BasePartRepository:
    """
    The base class of repositories for BasePart.
    """
    metaFilename = 'meta.txt'
    functionalityFilename = 'functionality.tsv'
    sequenceFilename = 'sequence.json'
    referenceFilename = 'reference.json'
    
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
    
    def count(self) -> int:
        """
        Count all parts in the database
        
        Returns
        -------
        int
            Total number of parts in the database.
        """
        return self.database.count()
    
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
    
    def preview(self, startIndex: int = 0, size: int = 100) -> PartsPreview:
        """
        Preview a subset of parts in the database

        Returns
        -------
        PartsPreview
            A PartsPreview object holding the meta-information about 
            the specified subset of parts.
        """
        IDs = self.database.idList()[startIndex : startIndex + size]
        names = [None] * len(IDs)
        functionalities = [None] * len(IDs)
        sequences = [None] * len(IDs)
        for i, ID in enumerate(IDs):
            part = self.retrieveByID(ID)
            names[i] = part.name
            functionalities[i] = part.functionality.name
            sequences[i] = part.sequence.insert()
        return PartsPreview(IDs, names, functionalities, sequences)
    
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
        metaInformation = metaFile.get(['name', 'functionality'])
        
        # Read the part functionality
        functionalityFilename = os.path.join(dataDir, 
                                             self.functionalityFilename)
        functionality = \
            BaseFunctionalityFactory.createFromFile(
                                            functionalityFilename, 
                                            metaInformation['functionality'])
        
        # Read the part sequence
        sequenceFilename = os.path.join(dataDir, self.sequenceFilename)
        sequence = PartSequenceFactory.createFromJsonFile(sequenceFilename)
        
        # Read the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'r') as referenceFile:
            references = ReferenceList.fromJSON(referenceFile.read())
        
        part = BasePart(ID, functionality, 
                        name = metaInformation['name'], 
                        sequence = sequence, 
                        references = references)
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
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'name': part.name, 
                      'functionality': part.functionality.name})
        
        # Write the part functionality
        functionalityFilename = os.path.join(dataDir, 
                                             self.functionalityFilename)
        BaseFunctionalityFactory.dumpToDataFile(part.functionality, 
                                                functionalityFilename)
        
        # Write the part sequence
        sequenceFilename = os.path.join(dataDir, self.sequenceFilename)
        PartSequenceFactory.dumpToDataFile(part.sequence, sequenceFilename)
        
        # Write the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'w') as referenceFile:
            referenceFile.write(part.references.toJSON())
        
        return ID
    
    def discard(self, ID: int):
        """
        Remove a BasePart from database.

        Parameters
        ----------
        ID : int
            The identity of a genetic part.
        
        Raises
        ------
        PartNotFoundException
            Raised when the part of specified ID does not exist.
        
        Returns
        -------
        None.
        """
        if not self.database.exists(ID):
            raise PartNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        for filename in (self.metaFilename, self.functionalityFilename, 
                         self.sequenceFilename, self.referenceFilename):
            filename = os.path.join(dataDir, filename)
            if os.path.isfile(filename):
                os.remove(filename)
        os.rmdir(dataDir)
