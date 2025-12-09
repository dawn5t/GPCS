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


class BaseCalibrator:
    """
    The base class for part calibrators.
    """
    def __init__(self):
        pass
    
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
        return [Y for X in experiments for Y in X.records.values() 
                if Y.gene is not None and part.ID in Y.gene.partIDs]
    
    def calibrate(self, part: BasePart, experiments: list[BaseExperiment]):
        """
        Calibrate a part with a list of experiments.

        Parameters
        ----------
        part : BasePart
            A genetic part to calibrate.
        experiments : list[BaseExperiment]
            A list of experiments based on which the functionality of the part 
            shall be calibrated.

        Returns
        -------
        None.
        """
        # Get all measurements associated with the part
        measurements = self.filterMeasurementByPart(experiments, part)
        
        # Get the name of all properties to be calibrated
        collectionFactory = ConditionalPropertyFactory()
        propertyMapping = collectionFactory.namesFromMeasurements(measurements)
        
        # Calibrate the property one-by-one
        factory = BasePropertyFactory()
        for name, relevantMeasurements in propertyMapping.items():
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
    
    def calibrateRelative(self, part: BasePart, referencePart: BasePart, 
                          experiments: list[BaseExperiment]):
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

        Returns
        -------
        None.
        """
        # Get all measurements associated with the part
        measurements = self.filterMeasurementByPart(experiments, part)
        
        # Get the name of all properties to be calibrated
        collectionFactory = ConditionalPropertyFactory()
        propertyMapping = collectionFactory.namesFromMeasurements(measurements)
        
        # Calibrate the properties of the reference part
        self.calibrate(referencePart, experiments)
        
        # Calibrate the property one-by-one
        for name, relevantMeasurements in propertyMapping.items():
            if name not in referencePart.functionality.properties:
                continue
            referenceProperty = referencePart.functionality.properties[name]
            
            environments = [X.environment for X in relevantMeasurements]
            factoryMap = {X: RelativePropertyFactory(list(referenceProperty.
                                                          getProperties(X)), 
                                                     referencePart.ID) 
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
