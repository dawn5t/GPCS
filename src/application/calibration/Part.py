#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:38:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExperimentDB, PartDB
from model.calibration.Calibrator import BaseCalibrator
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.part.PartRepository import BasePartRepository


class CalibrationResult:
    """
    The container class for part calibration results.
    """
    def __init__(self, successful: bool = False):
        """
        Initialize a CalibrationResult object.

        Parameters
        ----------
        successful : bool, optional
            Whether the calibration is successful. The default is False.

        Returns
        -------
        None.
        """
        self.successful = successful

class EnvironmentalCalibration:
    """
    The service class for calibrating genetic parts under different 
    experimental conditions (environments).
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a EnvironmentalCalibration object.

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
        self.experimentDB = ExperimentDB(config.staticResource)
        self.partDB = PartDB(config.staticResource)
    
    def calibrate(self, partID: int, experimentIDs: list[int], 
                  referencePartID: int = None) -> CalibrationResult:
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
        
        # Calibrate the part
        calibrator = BaseCalibrator()
        if referencePart:
            calibrator.calibrateRelative(part, referencePart, experiments)
        else:
            calibrator.calibrate(part, experiments)
        
        # Save the calibrated part
        partRepository.deposit(part)
        
        return CalibrationResult(True)
