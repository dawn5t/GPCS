#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Feb  4 10:29:57 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.database.StaticResource import CalibrationDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.filter.ValueFilter import CompoundValueFilter
from .Calibration import BaseCalibration
from .CalibrationException import CalibrationNotFoundException
from .CalibrationRepresentation import CalibrationsPreview


class BaseCalibrationRepository:
    """
    The base class of repositories for BaseCalibration.
    """
    metaFilename = 'meta.txt'
    filterNames = ['ID', 'name', 'date', 'author', 
                   'partID', 'contextID', 'experimentID']
    filterTypeMap = {'ID': int, 'name': str, 'date': str, 'author': str, 
                     'partID': int, 'contextID': int, 'experimentID': int}
    
    def __init__(self, database: CalibrationDB):
        """
        Initialize a BaseCalibrationRepository object.

        Parameters
        ----------
        database : CalibrationDB
            A database of calibrations.

        Returns
        -------
        None.
        """
        self.database = database
    
    def count(self) -> int:
        """
        Count all calibration records in the database
        
        Returns
        -------
        int
            Total number of calibrations in the database.
        """
        return self.database.count()
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a calibration of given identity already exists 
        in the database
        
        Parameters
        ----------
        ID : int
            The identity of the calibration to search.
        
        Returns
        -------
        bool
            Whether the specified experiment exists.
        """
        return self.database.exists(ID)
    
    def availabelFilters(self) -> list[str]:
        """
        Get the name of available filters (field names).

        Returns
        -------
        list[str]
            A list of string representing the field names that can be used in 
            building filters for previewing items.
        """
        return list(self.filterTypeMap.keys())
    
    def valueType(self, name: str) -> type:
        """
        Get the type of value for a specific field.

        Parameters
        ----------
        name : str
            The name of a field.

        Returns
        -------
        type
            The type of values for the given field.
        """
        return self.filterTypeMap.get(name, None)
    
    def preview(self, filter: CompoundValueFilter = None, startIndex: int = 0, 
                size: int = 100) -> CalibrationsPreview:
        """
        Preview a subset of calibrations in the database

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
        CalibrationsPreview
            A CalibrationsPreview object holding the meta-information about 
            the specified subset of calibrations.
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
                                          (item.ID, item.name, item.date, 
                                           item.author, item.partIDs, 
                                           item.contextIDs, item.experimentIDs))
            if matched:
                if matchedCount >= startIndex:
                    matchedItems.append(item)
                matchedCount += 1
            currentIndex += 1
        
        return CalibrationsPreview([X.ID for X in matchedItems], 
                                   [X.name for X in matchedItems], 
                                   [X.date for X in matchedItems], 
                                   [X.author for X in matchedItems], 
                                   [X.partIDs for X in matchedItems])
    
    def create(self) -> BaseCalibration:
        """
        Create a calibration with new identity.

        Returns
        -------
        BaseCalibration
            A new BaseCalibration object.
        """
        calibration = BaseCalibration(0, [])
        calibration.ID = self.deposit(calibration)
        calibration.date = self.database.getCurrentTime()
        return calibration
        
    def retrieveByID(self, ID: int) -> BaseCalibration:
        """
        Retrieve a calibration with given identity from database

        Parameters
        ----------
        ID : int
            The identity of a calibration.
        
        Raises
        ------
        CalibrationNotFoundException
            Raised when the calibration of specified ID does not exist.

        Returns
        -------
        BaseCalibration
            A BaseCalibration object containing the parameter space 
            for optimization.
        """
        if not self.exists(ID):
            raise CalibrationNotFoundException(ID)
        dataDir = self.database.dataDirectory(ID)
        
        # Read the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'date', 'author', 
                                        'calibrationType', 'partIDs', 
                                        'contextIDs', 'experimentIDs'])
        calibration = BaseCalibration(ID, metaInformation['partIDs'], 
                                      contextIDs = 
                                      metaInformation['contextIDs'], 
                                      experimentIDs = 
                                      metaInformation['experimentIDs'], 
                                      name = metaInformation['name'], 
                                      date = metaInformation['date'], 
                                      author = metaInformation['author'], 
                                      calibrationType = 
                                      metaInformation['calibrationType'])
        
        return calibration
    
    def deposit(self, calibration: BaseCalibration) -> int:
        """
        Deposit a calibration record into the database

        Parameters
        ----------
        calibration : BaseCalibration
            A calibration to deposit.

        Returns
        -------
        int
            An ID that can be used to retrieve the calibration.
        """
        ID = calibration.ID
        if not self.exists(ID):
            ID = self.database.getAvailableIntID()
            os.mkdir(self.database.dataDirectory(ID))
            if not self.exists(ID):
                return 0
        
        dataDir = self.database.dataDirectory(ID)
        
        # Write the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaFile.put({'name': calibration.name, 
                      'date': calibration.date, 
                      'author': calibration.author, 
                      'calibrationType': calibration.calibrationType, 
                      'partIDs': calibration.partIDs, 
                      'contextIDs': calibration.contextIDs, 
                      'experimentIDs': calibration.experimentIDs})
        
        return ID
    
    def discard(self, ID: int):
        """
        Remove a BaseCalibration from database.

        Parameters
        ----------
        ID : int
            The identity of a calibration.
        
        Raises
        ------
        CalibrationNotFoundException
            Raised when the calibration of specified ID does not exist.
        
        Returns
        -------
        None.
        """
        if not self.database.exists(ID):
            raise CalibrationNotFoundException(ID)
        
        dataDir = self.database.dataDirectory(ID)
        filename = os.path.join(dataDir, self.metaFilename)
        if os.path.isfile(filename):
            os.remove(filename)
        os.rmdir(dataDir)
    