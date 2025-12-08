#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:33:02 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Experiment import BaseExperiment
from model.part.Part import BasePart
from model.part.PropertyCollectionFactory import ConditionalPropertyFactory


class BaseCalibrator:
    """
    The base class for part calibrators.
    """
    def __init__(self):
        pass
    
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
        measurements = [Y for X in experiments for Y in X.records.values() 
                        if Y.gene is not None and part.ID in Y.gene.partIDs]
        
        # Get the name of all properties to be calibrated
        factory = ConditionalPropertyFactory()
        measureNames = set(X.result.name for X in measurements)
        propertyNames = factory.namesFromMeasurements(measurements)
        
        # Calibrate the property one-by-one
        for name in propertyNames:
            relevantMeasurements = [Y 
                                    for X in measureNames 
                                    for Y in measurements if Y.result.name==X]
            if name in part.functionality.properties.keys():
                # Update the existing property
                oldProperty = part.functionality.properties[name]
                newProperty = \
                    factory.updateFromMeasurements(oldProperty, 
                                                   relevantMeasurements)
            else:
                # Create a new property
                newProperty = \
                    factory.createFromMeasurements(relevantMeasurements)
            part.functionality.properties[name] = newProperty
