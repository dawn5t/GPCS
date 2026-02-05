#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:38:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import \
    CalibrationDB, ExperimentDB, PartDB
from model.calibration.CalibrationRepository import BaseCalibrationRepository
from model.calibration.Calibrator import BaseCalibrator
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.part.PartRepository import BasePartRepository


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
                  author: str = '') -> CalibrationResult:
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

        Returns
        -------
        CalibrationResult
            The result of calibration.
        """
        # Get the part to calibrate
        partRepository = BasePartRepository(self.partDB)
        part = partRepository.retrieveByID(partID)
        
        # Get the reference part(if provided)
        if referencePartID is None:
            referencePart = None
        else:
            referencePart = partRepository.retrieveByID(referencePartID)
        
        # Get the experiment datasets
        experimentRepository = BaseExperimentRepository(self.experimentDB)
        experiments = [experimentRepository.retrieveByID(X) 
                       for X in experimentIDs]
        
        # Create a calibration record
        calibration = self.repository.create()
        if len(name) == 0:
            name = 'Calibration of part {}'.format(partID)
        calibration.name = name
        calibration.author = author
        
        # Calibrate the part
        calibrator = BaseCalibrator()
        if referencePart:
            calibrator.calibrateRelative(calibration, part, referencePart, 
                                         experiments)
        else:
            calibrator.calibrate(calibration, part, experiments)
        
        # Save the calibrated part
        partRepository.deposit(part)
        
        # Save the calibration record
        ID = self.repository.deposit(calibration)
        
        return CalibrationResult(ID, True)
