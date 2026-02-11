#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:33:02 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from model.part.Part import BasePart
from model.part.PropertyFactory import \
    BasePropertyFactory, RelativePropertyFactory
from model.part.PropertyCollectionFactory import ConditionalPropertyFactory
from .Calibration import BaseCalibration
from .Sampler import BaseMeasurementSampler


class BaseCalibrator:
    """
    The base class for part calibrators.
    """
    def __init__(self, measurementMapper: BaseMeasurementSampler = None):
        """
        Initialize a BaseCalibrator object.

        Parameters
        ----------
        propertyMapper : BasePropertyMapper or NoneType, optional
            A BasePropertyMapper object used to map measures to property 
            names, or None if the default property mapper shall be used.
            The default is None.

        Returns
        -------
        None.
        """
        self.measurementMapper = measurementMapper or BaseMeasurementSampler()
    
    def filterMeasurementByPart(self, experiments: list[BaseExperiment], 
                                part: BasePart) -> list[BaseMeasurement]:
        """
        Filter the measurements in a list of experiments that are associated 
        with a specific genetic part.

        Parameters
        ----------
        experiments : list[BaseExperiment]
            A list of experiments to filter.
        part : BasePart
            A genetic part to calibrate.

        Returns
        -------
        list[BaseMeasurement]
            The filtered measurements associated with the given part.
        """
        return [Y for X in experiments for Y in X.records 
                if Y.gene is not None and part.ID in Y.gene.partIDs]
    
    def calibrate(self, part: BasePart, experiments: list[BaseExperiment], 
                  calibration: BaseCalibration = None):
        """
        Calibrate a part with a list of experiments.

        Parameters
        ----------
        part : BasePart
            A genetic part to calibrate.
        experiments : list[BaseExperiment]
            A list of experiments based on which the functionality of the part 
            shall be calibrated.
        calibration : BaseCalibration or NoneType, optional
            A BaseCalibration object representing the record of calibration 
            to update, or None if no record is involved.
            The default is None.

        Returns
        -------
        None.
        """
        # Get all measurements associated with the part
        measurements = self.filterMeasurementByPart(experiments, part)
        
        # Get the name of all properties to be calibrated
        measurementMapping = self.measurementMapper.group(measurements)
        
        # Calibrate the property one-by-one
        collectionFactory = ConditionalPropertyFactory()
        factory = BasePropertyFactory(calibrationID = calibration.ID)
        for name, relevantMeasurements in measurementMapping.items():
            environments = [X.environment for X in relevantMeasurements]
            factoryMap = {X: factory for X in environments}
            if name in part.functionality.properties.keys():
                # Update the existing property
                oldProperty = part.functionality.properties[name]
                newProperty = collectionFactory.updateFromMeasurements(
                                oldProperty, relevantMeasurements, factoryMap)
            else:
                # Create a new property
                newProperty = collectionFactory.createFromMeasurements(
                                            relevantMeasurements, factoryMap)
            part.functionality.properties[name] = newProperty
        
        if calibration is not None:
            calibration.partIDs = [part.ID]
            calibration.contextIDs = sorted(set(X.gene.contextID 
                                                for X in measurements))
            calibration.experimentIDs = [X.ID for X in experiments]
    
    def calibrateRelative(self, part: BasePart, referencePart: BasePart, 
                          experiments: list[BaseExperiment], 
                          calibration: BaseCalibration = None):
        """
        Calibrate a part with a list of experiments, using another part as a 
        reference.

        Parameters
        ----------
        part : BasePart
            A genetic part to calibrate.
        referencePart : BasePart
            A genetic part serving as the reference.
        experiments : list[BaseExperiment]
            A list of experiments based on which the functionality of the part 
            shall be calibrated.
        calibration : BaseCalibration or NoneType, optional
            A BaseCalibration object representing the record of calibration 
            to update, or None if no record is involved.
            The default is None.

        Returns
        -------
        None.
        """
        # Get all measurements associated with the part
        measurements = self.filterMeasurementByPart(experiments, part)
        
        # Get the name of all properties to be calibrated
        measurementMapping = self.measurementMapper.group(measurements)
        
        # Calibrate the properties of the reference part
        self.calibrate(referencePart, experiments, calibration)
        
        # Calibrate the property of the target part one-by-one
        collectionFactory = ConditionalPropertyFactory()
        for name, relevantMeasurements in measurementMapping.items():
            if name not in referencePart.functionality.properties:
                continue
            referenceProperty = referencePart.functionality.properties[name]
            
            environments = [X.environment for X in relevantMeasurements]
            factoryMap = {X: RelativePropertyFactory(list(referenceProperty.
                                                          getProperties(X)), 
                                                     referencePart.ID, 
                                                     calibrationID = 
                                                     calibration.ID) 
                          for X in environments}
            if name in part.functionality.properties.keys():
                # Update the existing property
                oldProperty = part.functionality.properties[name]
                newProperty = collectionFactory.updateFromMeasurements(
                                oldProperty, relevantMeasurements, factoryMap)
            else:
                # Create a new property
                newProperty = collectionFactory.createFromMeasurements(
                                            relevantMeasurements, factoryMap)
            part.functionality.properties[name] = newProperty
        
        if calibration is not None:
            calibration.calibrationType = 'relative'
            calibration.partIDs = [part.ID, referencePart.ID]
            calibration.contextIDs = sorted(set(X.gene.contextID 
                                                for X in measurements))
            calibration.experimentIDs = [X.ID for X in experiments]
