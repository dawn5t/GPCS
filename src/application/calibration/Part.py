#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:38:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import \
    CalibrationDB, ExperimentDB, PartDB
from infrastructure.localization.Message import MessageTranslation
from model.calibration.CalibrationRepository import BaseCalibrationRepository
from model.calibration.Calibrator import BaseCalibrator
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.part.PartRepository import BasePartRepository
from model.part.FunctionalityFactory import BaseFunctionalityFactory

class CalibrationResult:
    """
    The container class for part calibration results.
    """
    def __init__(self, ID: int, successful: bool = False, message: str = ''):
        """
        Initialize a CalibrationResult object.

        Parameters
        ----------
        ID : int
            An integer representing the identity of the calibration record, 
            required when retrieving it from the database.
        successful : bool, optional
            Whether the calibration is successful. The default is False.
        message : str, optional
            A string containing additional information about the calibration.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.successful = successful
        self.message = message

class EnvironmentalCalibration:
    """
    The service class for calibrating genetic parts under different 
    experimental conditions (environments).
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize an EnvironmentalCalibration object.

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
        self.repository = \
            BaseCalibrationRepository(CalibrationDB(config.staticResource))
        self.experimentDB = ExperimentDB(config.staticResource)
        self.partDB = PartDB(config.staticResource)
    
    def calibrate(self, partID: int, experimentIDs: list[int], 
                  referencePartID: int = None, name: str = '', 
                  author: str = '', propertyName: str = '', 
                  measureNames: list[str] = None) -> CalibrationResult:
        """
        Calibrate a part with a list of experiments.

        Parameters
        ----------
        partID : int
            The identity of a genetic part to calibrate.
        experimentIDs : list[int]
            The identity of a list of experiments, based on which the part 
            shall be calibrated.
        referencePartID : int, optional
            The identity of another genetic part served as a reference for 
            calibration.
            The default is None, i.e. no reference part is available.
        name : str, optional
            The name of the calibration record.
            The default is an empty string, i.e. generate a descriptive name 
            for the calibration.
        author : str, optional
            A string representing the author of the calibrate. 
            The default is an empty string.
        propertyName : str, optional
            The name of the property to calibrate.
            The default is an empty string, i.e. calibrate the default 
            property of the part.
        measureNames : list[str] or NoneType, optional
            A list of string representing the name of the measures in 
            experimental records from which the property could be calculated, 
            or None if the default measure names shall be used to search for 
            relevant experimental records.
            The default is None.

        Returns
        -------
        CalibrationResult
            The result of calibration.
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        
        result = CalibrationResult(0)
        
        # Get the part to calibrate
        partRepository = BasePartRepository(self.partDB)
        try:
            part = partRepository.retrieveByID(partID)
        except Exception as e:
            result.message = str(e)
            return result
        
        # Get the reference part(if provided)
        if referencePartID is None:
            referencePart = None
        else:
            try:
                referencePart = partRepository.retrieveByID(referencePartID)
            except Exception as e:
                result.message = str(e)
        
        # Determine the property to calibration
        if len(propertyName) == 0:
            propertyName = next(iter(part.functionality.properties.keys()))
        if propertyName not in part.functionality.properties:
            result.message = _('calibration of property "{}" is not '
                               'supported').format(propertyName)
            return result
        
        # Get the experiment datasets
        experimentRepository = BaseExperimentRepository(self.experimentDB)
        try:
            experiments = [experimentRepository.retrieveByID(X) 
                           for X in experimentIDs]
        except Exception as e:
            result.message = str(e)
        
        # Create a calibration record
        calibration = self.repository.create()
        if len(name) == 0:
            name = 'Calibration of part {}'.format(partID)
        calibration.name = name
        calibration.author = author
        
        # Select an appropriate property factory
        factory = \
            BaseFunctionalityFactory.getPropertyFactory(part.functionality, 
                                                        propertyName, 
                                                        measureNames)
        
        # Calibrate the part
        calibrator = BaseCalibrator(propertyFactory = factory)
        if referencePart:
            calibrator.calibrateRelative(part, referencePart, experiments, 
                                         calibration)
        else:
            calibrator.calibrate(part, experiments, calibration)
        
        if len(calibration.partIDs) == 0:
            calibration = self.repository.discard(calibration.ID)
            result.message = _('no part has been calibrated')
            return result
        
        # Save the calibrated part
        partRepository.deposit(part)
        
        # Save the calibration record
        ID = self.repository.deposit(calibration)
        
        return CalibrationResult(ID, True)
