#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:16:25 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from model.Catalog import CatalogOptions
from model.relationship.Maintenance import relationshipMutation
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
                size: int = 100,
                catalog: CatalogOptions | None = None) -> PartsPreview:
        """Apply catalog criteria and ordering before pagination; None keeps legacy behavior."""
        return self._catalogPreview(filter, None, startIndex, size, catalog)

    def previewByProperty(self, propertyFilter: CompoundValueFilter,
                          basicfilter: CompoundValueFilter = None,
                          startIndex: int = 0, size: int = 100,
                          catalog: CatalogOptions | None = None) -> PartsPreview:
        """Apply catalog criteria and ordering before pagination; None keeps legacy behavior."""
        return self._catalogPreview(basicfilter, propertyFilter, startIndex, size, catalog)

    def _catalogPreview(self, basicFilter, propertyFilter, startIndex, size, catalog):
        IDs = self.database.idList()
        if basicFilter is not None:
            # ID-only clauses can reject candidates without reading their content.
            # Mixed-field OR clauses remain in the full predicate below.
            identityClauses = [clause for clause in basicFilter.clauses
                               if set(clause.names()) == {'ID'}]
            if identityClauses:
                identities = CompoundValueFilter(identityClauses)
                IDs = [ID for ID in IDs if identities.evaluate(['ID'], (ID,))]
        metadataNames = ['ID', 'name', 'note']
        filterNames = set(basicFilter.names()) if basicFilter is not None else set()
        # Metadata predicates and ordering need full content only for the output page.
        if propertyFilter is None and filterNames.issubset(metadataNames):
            needsMetadata = bool(filterNames & {'name', 'note'}) or (
                catalog is not None and catalog.sortBy == 'name')
            rows = []
            for ID in IDs:
                row = {'ID': ID}
                if needsMetadata:
                    row.update(BaseMetafile(os.path.join(self.database.dataDirectory(ID),
                        self.metaFilename)).get(['name', 'note']))
                if basicFilter is None or basicFilter.evaluate(metadataNames,
                        tuple(row.get(name, '') for name in metadataNames)):
                    rows.append(row)
            if catalog is not None:
                rows = catalog.order(rows)
            total = len(rows)
            items = [self.retrieveByID(row['ID']) for row in rows[startIndex:startIndex + size]]
        else:
            matches = []
            for ID in IDs:
                item = self.retrieveByID(ID)
                if basicFilter is not None and not basicFilter.evaluate(self.filterNames,
                        (item.ID, item.name, item.note, ','.join(item.functionality.names),
                         item.sequence.insert())):
                    continue
                if propertyFilter is not None and propertyFilter.names():
                    names = list(item.functionality.allPropertyNames())
                    if any(name not in names for name in propertyFilter.names()):
                        continue
                    values = [[prop.value.value.value
                               for model in item.functionality.models
                               for prop in model.getProperty(name).getAll()]
                              for name in names]
                    if not propertyFilter.matchAny(names, values):
                        continue
                matches.append({'ID': item.ID, 'name': item.name, 'part': item})
            if catalog is not None:
                matches = catalog.order(matches)
            total = len(matches)
            items = [row['part'] for row in matches[startIndex:startIndex + size]]
        return PartsPreview([item.ID for item in items], [item.name for item in items],
                            [item.functionality.name for item in items],
                            [item.sequence.insert() for item in items],
                            parts=items, totalCount=total)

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
    
    @relationshipMutation("part")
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
    
    @relationshipMutation("part")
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
