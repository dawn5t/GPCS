#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:16:25 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.relationship.Index import relationshipMutation
from infrastructure.database.StaticResource import PartDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.filter.FilteredQuery import BaseFilteredQuery
from infrastructure.filter.ValueFilter import CompoundValueFilter
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.search.Entity import BasePartSearch
from model.quantity.MeasureCollection import MeasureList
from .FunctionalityFactory import BaseFunctionalityFactory
from .SequenceFactory import PartSequenceFactory
from .Part import BasePart
from .PartException import PartNotFoundException
from .PartRepresentation import PartsPreview


class BasePartRepository(BasePartSearch, BaseFilteredQuery):
    """
    The base class of repositories for BasePart.
    """
    metaFilename = 'meta.txt'
    functionalityFilename = 'functionality.tsv'
    measureFilename = 'measure.json'
    sequenceFilename = 'sequence.json'
    referenceFilename = 'reference.json'
    filterNames = ['ID', 'name', 'note', 'functionality', 'sequence']
    filterTypeMap = {'ID': int, 'name': str, 'note': str, 
                     'functionality': str, 'sequence': str}
    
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
                size: int = 100) -> PartsPreview:
        """
        Preview a subset of parts in the database
        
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
        PartsPreview
            A PartsPreview object holding the meta-information about 
            the specified subset of parts.
        """
        IDs = self.database.idList()
        currentIndex = 0
        matchedCount = 0
        matchedItems = []
        while len(matchedItems) < size and currentIndex < len(IDs):
            item = self.retrieveByID(IDs[currentIndex])
            if filter is None:
                matched = True
            else:
                matched = filter.evaluate(self.filterNames, 
                                          (item.ID, item.name, item.note, 
                                           ','.join(item.functionality.names), 
                                           item.sequence.insert()))
            if matched:
                if matchedCount >= startIndex:
                    matchedItems.append(item)
                matchedCount += 1
            currentIndex += 1
        
        return PartsPreview([X.ID for X in matchedItems],
                            [X.name for X in matchedItems],
                            [X.functionality.name for X in matchedItems],
                            [X.sequence.insert() for X in matchedItems],
                            parts=matchedItems)

    def previewByProperty(self, propertyFilter: CompoundValueFilter, 
                          basicfilter: CompoundValueFilter = None, 
                          startIndex: int = 0, size: int = 100) \
                         -> PartsPreview:
        """
        Preview a subset of parts with property filtering.

        Parameters
        ----------
        propertyFilter : CompoundValueFilter
            A CompoundValueFilter object holding the filtering criteria for 
            part properties.
        basicfilter : CompoundValueFilter or NoneType, optional
            A CompoundValueFilter object holding the filtering criteria for 
            basic information (meta-information), or None if no filtering.
            The default is None.
        startIndex : int, optional
            The index of the first matched item to include.
            The default is 0, i.e. including from the first matched item.
        size : int, optional
            The size of each page. The default is 100.

        Returns
        -------
        PartsPreview
            A PartsPreview object holding the meta-information about
            the specified subset of parts.
        """
        IDs = self.database.idList()
        currentIndex = 0
        matchedCount = 0
        matchedItems = []

        filterNames = propertyFilter.names()
        while len(matchedItems) < size and currentIndex < len(IDs):
            item = self.retrieveByID(IDs[currentIndex])
            currentIndex += 1

            propertyNames = item.functionality.allPropertyNames()
            if any(X not in propertyNames for X in filterNames):
                continue
            
            propertyNames = list(propertyNames)
            propertyValues = [[Z.value.value.value 
                               for Y in item.functionality.models 
                               for Z in Y.getProperty(X).getAll()] 
                              for X in propertyNames]
            matched = propertyFilter.matchAny(propertyNames, propertyValues)
            
            if matched and basicfilter is not None:
                matched &= basicfilter.evaluate(self.filterNames, 
                                                (item.ID, item.name, item.note,
                                                 ';'.join(item.functionality.
                                                          names), 
                                                 item.sequence.insert()))
            
            if matched:
                if matchedCount >= startIndex:
                    matchedItems.append(item)
                matchedCount += 1

        return PartsPreview([X.ID for X in matchedItems],
                            [X.name for X in matchedItems],
                            [X.functionality.name for X in matchedItems],
                            [X.sequence.insert() for X in matchedItems],
                            parts=matchedItems)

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
            Raised when the part of specified ID does not exist.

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
        metaInformation = metaFile.get(['name', 'functionality', 'note'])
        
        # Read the part functionality
        functionalityFilename = os.path.join(dataDir, 
                                             self.functionalityFilename)
        measureFilename = os.path.join(dataDir, self.measureFilename)
        if os.path.isfile(measureFilename):
            with open(measureFilename, 'r') as measureFile:
                measures = MeasureList.fromJSON(measureFile.read())
        else:
            measures = None
        functionality = \
            BaseFunctionalityFactory.createFromFile(
                                            metaInformation['functionality'], 
                                            functionalityFilename, measures)
        
        # Read the part sequence
        sequenceFilename = os.path.join(dataDir, self.sequenceFilename)
        sequence = PartSequenceFactory.createFromJsonFile(sequenceFilename)
        
        # Read the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'r') as referenceFile:
            references = ReferenceList.fromJSON(referenceFile.read())
        
        part = BasePart(ID, functionality, 
                        name = metaInformation['name'], 
                        note = metaInformation.get('note', ''), 
                        sequence = sequence, 
                        references = references)
        return part
    
    @relationshipMutation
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
        metaFile.put({'name': part.name, 'note': part.note, 
                      'functionality': part.functionality.name})
        
        # Write the part functionality
        functionalityFilename = os.path.join(dataDir, 
                                             self.functionalityFilename)
        measureFilename = os.path.join(dataDir, self.measureFilename)
        measures = \
            BaseFunctionalityFactory.dumpToFile(part.functionality, 
                                                functionalityFilename)
        with open(measureFilename, 'w') as measureFile:
            measureFile.write(measures.toJSON())
        
        # Write the part sequence
        sequenceFilename = os.path.join(dataDir, self.sequenceFilename)
        PartSequenceFactory.dumpToDataFile(part.sequence, sequenceFilename)
        
        # Write the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'w') as referenceFile:
            referenceFile.write(part.references.toJSON())
        
        return ID
    
    @relationshipMutation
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
                         self.measureFilename, self.sequenceFilename, 
                         self.referenceFilename):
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
    
    def searchBySequence(self, sequence: str) -> list[int]:
        """
        Overrides BasePartSearch.searchBySequence().
        """
        IDs = []
        for ID in self.database.idList():
            filename = os.path.join(self.database.dataDirectory(ID), 
                                    self.sequenceFilename)
            if os.path.isfile(filename):
                sequenceObject = \
                    PartSequenceFactory.createFromJsonFile(filename)
                if sequenceObject.insert() == sequence:
                    IDs.append(ID)
        return IDs
