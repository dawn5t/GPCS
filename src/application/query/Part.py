#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 12:14:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from infrastructure.reference.ReferenceResolver import \
    DatabaseReferenceResolver
from model.part.PartRepository import BasePartRepository
from model.part.Property import RelativeProperty
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Result import BaseQueryResult, Measure, Reference


class PartsView(BaseQueryResult):
    """
    The class holding the view of genetic parts.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None, 
                 names: list[str] = None, functionalities: list[str] = None, 
                 sequences: list[str] = None):
        """
        Initialize a PartView object.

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
            A list of integers representing the identity of each part.
            The default is None, i.e. no matched part in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        functionalities : list[str] or NoneType, optional
            A list of strings representing the functionality of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        sequences : list[str] or NoneType, optional
            A list of strings representing the sequence of each part. 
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
        self.functionalities = functionalities
        self.sequences = sequences

class PartPropertyView:
    """
    The container class holding the view of part properties.
    """
    def __init__(self, name: str, property: Measure, 
                 environment: list[Measure] = None, referenceID: int = None, 
                 calibrationID: int = None):
        """
        Initialize a PartPropertyView object.

        Parameters
        ----------
        name : str
            The name of the property.
        property : Measure
            A Measure object representing the physical property that 
            characterizes the property.
        environment : list[Measure] or NoneType, optional
            A list of Measure objects representing the environmental 
            conditions used to characterize the property, or None if no 
            associated environmental conditions.
            The default is None.
        referenceID : int or NoneType, optional
            An integer reresenting the reference part when the property is a 
            relative one, or None if the property is an absolute one.
            The default is None.
        calibrationID : int or NoneType, optional
            An integer indicating the identity of the calibration performed  
            to obtain the property, or None if no associated calibration.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.property = property
        self.environment = environment or list()
        self.referenceID = referenceID
        self.calibrationID = calibrationID

class PartSequenceView:
    """
    The container class holding the view of a part sequence.
    """
    def __init__(self, sequence: str, start: int = 0, insertStart: int = 0, 
                 insertStop: int = None):
        """
        Initialize a PartSequenceView object.

        Parameters
        ----------
        sequence : str
            The complete sequence of the part.
        start : int, optional
            The conventional start site (+1 position) along the sequence.
            The default is 0, i.e. the first character in the sequence.
        insertStart : int, optional
            The start position of insert fragment along the sequence, or 
            None if the insert begins at the first character in the sequence.
            The default is None.
        insertStop : int or NoneType, optional
            The stop position of insert fragment along the sequence, or 
            None if the insert ends at the last character in the sequence.
            The default is None.

        Returns
        -------
        None.
        """
        self.sequence = sequence
        self.start = start
        self.insertStart = insertStart
        self.insertStop = insertStop
        
class PartView(BaseQueryResult):
    """
    The class holding the view of a single genetic part.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', functionality: str = '', 
                 sequence: PartSequenceView = None, 
                 properties: list[PartPropertyView] = None, 
                 references: list[Reference] = None):
        """
        Initialize a PartView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the part.
            The default is 0.
        name : str, optional
            A string representing the name of the part. 
            The default is an empty string.
        functionality : str, optional
            A string representing the functionality of the part. 
            The default is an empty string.
        sequence : PartSequenceView or NoneType, optional
            A PartSequenceView object representing the sequence of the part, 
            or None if no associated sequence.
            The default is None.
        properties : list[PartPropertyView] or NoneType, optional
            A list of PartPropertyView objects containing the properties 
            of the part, or None if no associated property.
            The default is None.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the part, 
            or None if no associated references.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID
        self.name = name
        self.functionality = functionality
        self.sequence = sequence
        self.properties = properties
        self.references = references

class PartQuery:
    """
    The service class for querying genetic parts.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a PartQuery object.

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
        database = PartDB(self.config.staticResource)
        self.repository = BasePartRepository(database)
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a part of specified ID exists in the repository

        Parameters
        ----------
        ID : int
            Identity of a part.

        Returns
        -------
        bool
            True if the specified part exists, False otherwise.
        """
        return self.repository.exists(ID)
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None) -> PartsView:
        """
        View the parts in the database.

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
        PartView
            A PartView representing a view of the specified parts.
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
        return PartsView(True, pagination = paginationResult, 
                         IDs = preview.IDs, names = preview.names,  
                         functionalities = preview.functionalities, 
                         sequences = preview.sequences)
    
    def viewDetail(self, ID: int) -> PartView:
        """
        View a part in the database.

        Returns
        -------
        PartView
            A PartView representing a view of the specified part.
        """
        part = self.repository.retrieveByID(ID)
        properties = [PartPropertyView(name, 
                                       property = 
                                       Measure(property.value.name, 
                                               property.value.value, 
                                               property.value.unit), 
                                       environment = 
                                       [Measure(X.name, X.value, X.unit) 
                                        for X in environment.conditions], 
                                       referenceID = property.referenceID 
                                       if isinstance(property,RelativeProperty)
                                       else None, 
                                       calibrationID = property.calibrationID) 
                      for name, collections in 
                          part.functionality.properties.items() 
                      for environment, properties in collections.items() 
                      for property in properties]
        sequence = PartSequenceView(str(part.sequence), part.sequence.start, 
                                    part.sequence.insertStart, 
                                    len(part.sequence) 
                                    if part.sequence.insertStop is None 
                                    else part.sequence.insertStop)
        referenceResolver = DatabaseReferenceResolver(self.config.
                                                      referenceOption)
        references = [Reference(X.referenceType, X.ID, X.getNamespace(), 
                                referenceResolver.resolveURL(X)) 
                      for X in part.references]
        return PartView(True, ID = ID, name = part.name, 
                        functionality = part.functionality.name, 
                        sequence = sequence, properties = properties, 
                        references = references)
