#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:33:02 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from model.part.FunctionalityFactory import BaseFunctionalityFactory
from model.part.Part import BasePart
from model.part.PropertyFactory import BasePropertyFactory
from model.part.PropertyCollection import ConditionalProperty, PropertyList
from model.part.PropertyStatistics import PropertyStatisticalFunction
from .Calibration import BaseCalibration
from .Sampler import PropertySampler


class BaseCalibrator:
    """
    The base class for part calibrators.
    """
    def __init__(self, measurementMapper: PropertySampler = None, 
                 propertyFactory: BasePropertyFactory = None):
        """
        Initialize a BaseCalibrator object.

        Parameters
        ----------
        measurementMapper : BasePropertyMapper or NoneType, optional
            A measurementMapper object used to map measurements to property 
            names, or None if the default property mapper shall be used.
            The default is None.
        propertyFactory : BasePropertyFactory or NoneType, optional
            A BasePropertyFactory object used to create or update property 
            values, or None if the default property factory shall be used.
            The default is None.

        Returns
        -------
        None.
        """
        if propertyFactory is None:
            propertyFactory = BasePropertyFactory()
        self.propertyFactory = propertyFactory
        
        if measurementMapper is None:
            measurementMapper = PropertySampler(self.propertyFactory.mapper)
        self.measurementMapper = measurementMapper
    
    def filterBackgroundByPart(self, experiments: list[BaseExperiment], 
                               part: BasePart, 
                               references: list[BaseMeasurement]) \
                              -> list[BaseMeasurement]:
        """
        Filter the measurements in a list of experiments that could be used 
        as background for calibrating a specific genetic part.

        Parameters
        ----------
        experiments : list[BaseExperiment]
            A list of experiments to filter.
        part : BasePart
            A genetic part to calibrate.
        references : list[BaseMeasurement]
            A list of measurements associated with the part and to which 
            the background measurement shall be in contrast.

        Returns
        -------
        list[BaseMeasurement]
            The filtered measurements serving as the background for 
            the given part.
        """
        filteredMeasurements = []
        for experiment in experiments:
            measurements = experiment.getRecords(True)
            filteredMeasurements += \
                self.measurementMapper.sampleBackground(measurements, 
                                                        references)
        return filteredMeasurements
    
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
        return [Y for X in experiments for Y in X.getRecords(True) 
                if Y.gene is not None and part.ID in Y.gene.partIDs]
    
    def calibratePropertyCollection(self, oldCollection: ConditionalProperty, 
                                    newCollection: ConditionalProperty) \
                                   -> ConditionalProperty:
        """
        Calibrate a collection of properties.

        Parameters
        ----------
        oldCollection : ConditionalProperty
            A ConditionalProperty object holding the original conditional 
            properties to be updated.
        newCollection : ConditionalProperty
            A ConditionalProperty object holding the new conditional 
            properties.

        Returns
        -------
        ConditionalProperty
            A ConditionalProperty object holding the updated conditional 
            properties.
        """
        oldCollection = oldCollection.clone()
        for environment, newProperties in newCollection.items():
            if environment in oldCollection.environments():
                properties = oldCollection.getProperties(environment)
                for newProperty in newProperties:
                    if properties.exist(newProperty.name):
                        for property in properties.getByName(newProperty.name):
                            properties.update(property, newProperty)
                    else:
                        properties.add(newProperty)
            else:
                properties = newProperties
            oldCollection.setProperties(properties, environment)
        return oldCollection
    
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
        mapper = self.measurementMapper
        measurementMap = mapper.groupByProperty(measurements)
        
        # Determine the factory and statistic for calibration
        factory = self.propertyFactory
        if calibration is not None:
            factory.setCalibrationID(calibration.ID)
        statistic = PropertyStatisticalFunction(factory.statistic)
        
        # Calibrate the property one-by-one
        updated = False
        for name, measurementGroup in measurementMap.items():
            propertyMap = {}
            for environment, measurementSubgroup in \
                mapper.groupByEnvironment(measurementGroup).items():
                backgroundMeasurements = \
                    self.filterBackgroundByPart(experiments, part, 
                                                measurementSubgroup)
                newProperties = self.createProperties(measurementSubgroup, 
                                                      mapper,factory,statistic, 
                                                      backgroundMeasurements)
                if len(newProperties) > 0:
                    propertyMap[environment] = newProperties
            
            if len(propertyMap) > 0:
                newProperty = ConditionalProperty(name, propertyMap)
                updated = True
            else:
                continue
            
            if name in part.functionality.properties.keys():
                # Update the existing property
                oldProperty = part.functionality.properties[name]
                newProperty = self.calibratePropertyCollection(oldProperty,
                                                               newProperty)
            part.functionality.properties[name] = newProperty
        
        if updated and calibration is not None:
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
        mapper = self.measurementMapper
        measurementMap = mapper.groupByProperty(measurements)
        
        # Calibrate the properties of the reference part
        self.calibrate(referencePart, experiments, calibration)
        
        # Determine the factory and statistic for calibration
        factory = self.propertyFactory
        statistic = PropertyStatisticalFunction(factory.statistic)
        subfactoryClass = \
            BaseFunctionalityFactory.getRelativePropertyFactory(factory, 
                                                                part.
                                                                functionality)
        
        # Calibrate the property of the target part one-by-one
        updated = False
        for name, measurementGroup in measurementMap.items():
            if name not in referencePart.functionality.properties:
                continue
            referenceProperty = referencePart.functionality.properties[name]
            referenceEnvironments = referenceProperty.environments()
            
            propertyMap = {}
            for environment, measurementSubgroup in \
                mapper.groupByEnvironment(measurementGroup).items():
                if environment not in referenceEnvironments:
                    continue
                factory = subfactoryClass(self.propertyFactory, 
                                          referenceProperty.
                                          getProperties(environment), 
                                          referencePart.ID)
                backgroundMeasurements = \
                    self.filterBackgroundByPart(experiments, part, 
                                                measurementSubgroup)
                newProperties = self.createProperties(measurementSubgroup, 
                                                      mapper,factory,statistic, 
                                                      backgroundMeasurements)
                if len(newProperties) > 0:
                    propertyMap[environment] = newProperties
            
            if len(propertyMap) > 0:
                newProperty = ConditionalProperty(name, propertyMap)
                updated = True
            else:
                continue
            
            if name in part.functionality.properties.keys():
                # Update the existing property
                oldProperty = part.functionality.properties[name]
                newProperty = self.calibratePropertyCollection(oldProperty,
                                                               newProperty)
            part.functionality.properties[name] = newProperty
        
        if updated and calibration is not None:
            calibration.calibrationType = 'relative'
            calibration.partIDs = [part.ID, referencePart.ID]
            calibration.contextIDs = sorted(set(X.gene.contextID 
                                                for X in measurements))
            calibration.experimentIDs = [X.ID for X in experiments]
    
    @staticmethod
    def createProperties(measurements: list[BaseMeasurement], 
                         mapper: PropertySampler, factory: BasePropertyFactory,
                         statistic: PropertyStatisticalFunction, 
                         backgroundMeasurements: list[BaseMeasurement] = None)\
                        -> PropertyList:
        """
        Create properties from a list of measurements.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of measurements from which properties shall be created.
        mapper : PropertySampler
            A PropertySampler object used to map measurements to the relevant 
            properties.
        factory : BasePropertyFactory
            A BasePropertyFactory object used to create specific types of 
            properties.
        statistic : PropertyStatisticalFunction or NoneType, optional
            A PropertyStatisticalFunction object used to calculate a statistic 
            on a collection of properties.
        backgroundMeasurements : list[BaseMeasurement] or NoneType, optional
            A list of BaseMeasurement object representing the background 
            for **measurements**, or None if no background.
            The default is None.

        Returns
        -------
        PropertyList
            A PropertyList object holding the properties created from 
            the given measurements.
        """
        measurementGroups = mapper.group(measurements).values()
        measureGroups = [[Y.result for Y in X] for X in measurementGroups]
        backgroundMeasures = [X.result for X in backgroundMeasurements]
        properties = [factory.createFromMeasures(X, backgroundMeasures) 
                      for X in measureGroups]
        if len(properties) > 0:
            return PropertyList({statistic(properties)})
        return PropertyList()
