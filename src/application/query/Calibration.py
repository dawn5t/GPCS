#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Feb  4 11:05:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import CalibrationDB
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from model.calibration.CalibrationRepository import BaseCalibrationRepository
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Result import BaseQueryResult


class CalibrationsView(BaseQueryResult):
    """
    The class holding the view of genetic calibrations.
    """
    def __init__(self, successful = False, message = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None,
                 names: list[str] = None, dates: list[str] = None, 
                 authors: list[str] = None, partIDs: list[list[int]] = None):
        """
        Initialize a CalibrationView object.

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
            A list of integers representing the identity of each calibration.
            The default is None, i.e. no matched calibration in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each calibration. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each calibration. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        dates : list[str] or NoneType, optional
            A list of strings representing the date of each calibration. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        authors : list[str] or NoneType, optional
            A list of strings representing the author of each calibration. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        partIDs: list[list[int]] or NoneType, optional
            A list of lists of integers representing the identity of genetic 
            parts calibrated in each calibration.
            The length of the outer list equals to the length of **IDs**, and 
            the length of each inner list equals to the number of parts 
            calibrated in the corresponding calibration.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.pagination = pagination
        self.IDs = IDs
        self.names = names
        self.dates = dates
        self.authors = authors
        self.partIDs = partIDs

class CalibrationView(BaseQueryResult):
    """
    The class holding the view of a single calibration record.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', date: str = '', 
                 author: str = '', calibrationType: str = '', 
                 partIDs: list[int] = None, contextIDs: list[int] = None, 
                 experimentIDs: list[int]=None):
        """
        Initialize an CalibrationView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the experiment.
            The default is 0.
        name : str, optional
            A string representing the name of the experiment. 
            The default is an empty string.
        date : str, optional
            A string representing the date of the experiment. 
            The default is an empty string.
        author : str, optional
            A string representing the author of the experiment. 
            The default is an empty string.
        calibrationType: str, optional
            A string representing the type of the calibration.
            The default is an empty string.
        partIDs : list[RecordView] or NoneType, optional
            A list of integers representing the identity of the genetic parts 
            have been calibrated, or None if no associated parts.
            The default is None.
        contextIDs : list[RecordView] or NoneType, optional
            A list of integers representing the identity of the genetic 
            contexts in which the genetic parts have been calibrated, 
            or None if no associated parts.
            The default is None.
        experimentIDs : list[RecordView] or NoneType, optional
            A list of integers representing the identity of the experimental  
            datasets based on which the genetic parts have been calibrated, 
            or None if no associated parts.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID
        self.name = name
        self.date = date
        self.author = author
        self.calibrationType = calibrationType
        self.partIDs = partIDs
        self.contextIDs = contextIDs
        self.experimentIDs = experimentIDs

class CalibrationQuery:
    """
    The service class for querying experimental datasets.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize an CalibrationQuery object.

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
        database = CalibrationDB(self.config.staticResource)
        self.repository = BaseCalibrationRepository(database)
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an experiment of specified ID exists in the repository

        Parameters
        ----------
        ID : int
            Identity of an experiment.

        Returns
        -------
        bool
            True if the specified experiment exists, False otherwise.
        """
        return self.repository.exists(ID)
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None) -> CalibrationsView:
        """
        View the experiments in the database.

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
        CalibrationView
            A CalibrationView representing a view of the specified experiments.
        """
        if pagination is None:
            pagination = PaginationOption()
        
        if filters is not None:
            availableFilters = self.repository.availabelFilters()
            filters = CompoundValueFilterFactory.createFromFilters(
                [(X.name, X.operator, 
                  self.repository.valueType(X.name)(X.value)) 
                 for X in filters if X.name in availableFilters])
        
        preview = self.repository.preview(filters, pagination.start(),
                                          pagination.size)
        
        paginationResult = \
            PaginationResult.fromOptionAndResult(pagination, preview.IDs, 
                                                 self.repository.count())
        return CalibrationsView(True, pagination = paginationResult, 
                               IDs = preview.IDs, names = preview.names, 
                               dates = preview.dates, 
                               authors = preview.authors, 
                               partIDs = preview.partIDs)
    
    def viewDetail(self, ID: int) -> CalibrationView:
        """
        View a calibration record in the database.

        Parameters
        ----------
        ID : int
            An integer representing the identity of the calibration to view.
        
        Returns
        -------
        CalibrationView
            A CalibrationView representing a view of the specified calibration.
        """
        calibration = self.repository.retrieveByID(ID)
        return CalibrationView(True, ID = ID, name = calibration.name, 
                               date = calibration.date, 
                               author = calibration.author, 
                               calibrationType = calibration.calibrationType, 
                               partIDs = calibration.partIDs, 
                               contextIDs = calibration.contextIDs, 
                               experimentIDs = calibration.experimentIDs)
