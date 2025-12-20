#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug 16 16:39:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Table import MeasuredTableFile
from infrastructure.file.XTSV import XtsvFile
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.search.Entity import BaseEntitySearch
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from .Experiment import BaseExperiment
from .ExperimentException import \
    ContextIdsNotFoundException, ContextNamesNotFoundException, \
    PartIdsNotFoundException, PartNamesNotFoundException
from .Measurement import BaseMeasurement
from .TabularMeasurementFactory import TabularMeasurementFactory


class BaseExperimentFactory:
    """
    The base class of factories for BaseExperiment.
    """
    def __init__(self):
        """
        Initialize a BaseExperimentFactory object.

        Returns
        -------
        None.
        """
        self.contextMapper = None
        self.partMapper = None
    
    def setContextMapper(self, mapper: BaseEntitySearch):
        """
        Set the searching service provider (mapper) for genetic contexts.

        Parameters
        ----------
        mapper : BaseEntitySearch
            A BaseEntitySearch object providing the context searching service.

        Returns
        -------
        None.
        """
        self.contextMapper = mapper
    
    def setPartMapper(self, mapper: BaseEntitySearch):
        """
        Set the searching service provider (mapper) for genetic parts.

        Parameters
        ----------
        mapper : BaseEntitySearch
            A BaseEntitySearch object providing the part searching service.

        Returns
        -------
        None.
        """
        self.partMapper = mapper
    
    def checkContexts(self, measurements: list[BaseMeasurement]) -> bool:
        """
        Check the validity of associated contexts for a list of measurements.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of BaseMeasurement objects whose associated contexts 
            are to be checked.

        Raises
        ------
        ContextIdsNotFoundException
            Raised when any associated context cannot be found.
        
        Returns
        -------
        bool
            Whether the contexts associated with the given measurements 
            are valid.
        """
        nonexistentIDs = set()
        for record in measurements:
            if record.gene is not None and \
               not self.contextRepository.exists(record.gene.contextID):
                nonexistentIDs.add(record.gene.contextID)
        if len(nonexistentIDs) > 0:
            raise ContextIdsNotFoundException(nonexistentIDs)
        
        return True
    
    def checkParts(self, measurements: list[BaseMeasurement]) -> bool:
        """
        Check the validity of associated parts for a list of measurements.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of BaseMeasurement objects whose associated parts are to 
            be checked.

        Raises
        ------
        PartIdsNotFoundException
            Raised when any associated part cannot be found.
        
        Returns
        -------
        bool
            Whether the parts associated with the given measurements are valid.
        """
        nonexistentIDs = set()
        for record in measurements:
            if record.gene is not None:
                nonexistentIDs.update({X for X in record.gene.partIDs 
                                       if not 
                                       self.contextRepository.exists(X)})
        if len(nonexistentIDs) > 0:
            raise PartIdsNotFoundException(nonexistentIDs)
        
        return True
    
    def regularizeMeasurements(self, measurements: list[BaseMeasurement]):
        """
        Regularize the identity of associated contexts and parts for a list of 
        measurements.

        Parameters
        ----------
        measurements : list[BaseMeasurement]
            A list of BaseMeasurement objects whose associated contexts and 
            parts are to be regularized.

        Returns
        -------
        None.
        """
        # Check for the validity of associated contexts
        if self.contextMapper:
            # Convert context names to identities
            nonexistentNames = set()
            for record in measurements:
                if record.gene is None:
                    continue
                name = record.gene.contextID
                matchedIDs = self.contextMapper.searchByName(name)
                if len(matchedIDs) > 0:
                    record.gene.contextID = matchedIDs[0]
                else:
                    nonexistentNames.add(name)
            if len(nonexistentNames) > 0:
                raise ContextNamesNotFoundException(nonexistentNames)
        else:
            self.checkContexts(measurements)
        
        # Check for the validity of associated parts
        if self.partMapper:
            # Convert part names to identities
            nonexistentNames = set()
            for record in measurements:
                if record.gene is None:
                    continue
                matchedIDs = [self.partMapper.searchByName(X) 
                              for X in record.gene.partIDs if X is not None]
                if any(len(X) == 0 for X in matchedIDs):
                    nonexistentNames.update({X for X, Y in 
                                             zip(record.gene.partIDs, 
                                                 matchedIDs) if len(Y) == 0})
                else:
                    record.gene.partIDs = {X[0] for X in matchedIDs}
            if len(nonexistentNames) > 0:
                raise PartNamesNotFoundException(nonexistentNames)
        else:
            self.checkParts(measurements)
        
        return measurements
    
    def createFromCsvFile(self, csvFilename: str, 
                          targetColumnNames: list[str], 
                          conditionColumnNames: list[str], 
                          globalConditionNames: list[str], 
                          partColumnNames: list[str] = None, 
                          contextColumnName: str = None, 
                          recordIdColumnName: str = None, 
                          sampleIdColumnName: str = None, 
                          references: ReferenceList = None) -> BaseExperiment:
        """
        Create a BaseExperiment object from an XTSV file.

        Parameters
        ----------
        xtsvFilename : str
            The path to an XTSV file.
        targetColumnNames : list[str]
            The name of the columns containing measurement targets.
        conditionColumnNames : list[str]
            The name of the columns containing experimental conditions.
        globalConditionNames : list[str]
            The name of the columns containing global experimental conditions.
        partColumnNames : list[str] or NoneType, optional
            The name of the columns containing the identity of associated 
            genetic parts.
            The default is None, i.e. no identity information is available.
        contextColumnName : str or NoneType, optional
            The name of the column containing the identity of associated 
            genetic contexts.
            The default is None, i.e. no identity information is available.
        recordIdColumnName : str or NoneType, optional
            The name of the column containing the identity of each experimental  
            records.
            The default is None, i.e. no identity information is available.
        sampleIdColumnName : str or NoneType, optional
            The name of the column containing the identity of each sample.
            The default is None, i.e. no sample information is available.
        references : ReferenceList or NoneType, optional
            A list of references to the part, or None if no known reference.
            The default is None.

        Returns
        -------
        BaseExperiment
            A BaseExperiment object holding the experimental records parsed 
            from the XTSV file.
        """
        file = MeasuredTableFile(csvFilename, delimiter = ',')
        columnNames = file.columnNames()
        rows = file.getByRow(1)
        
        # Parse global environmental conditions
        globalEnvironment = BaseEnvironment()
        for i, columnName in enumerate(columnNames):
            if columnName not in globalConditionNames:
                continue
            values = [X[i] for X in rows]
            if len(values) > 0 and all(X == values[0] for X in values):
                globalEnvironment.conditions.add(
                    BaseMeasure(columnName, values[0].value, values[0].unit))
        
        # Parse experimental records
        targetColumns = {X: [Y[i] for Y in rows] 
                         for i, X in enumerate(columnNames) 
                         if X in targetColumnNames}
        conditionColumns = {X: [Y[i] for Y in rows] 
                            for i, X in enumerate(columnNames) 
                            if X in conditionColumnNames}
        partIdColumns = [[Y[i].value for Y in rows] 
                         for i, X in enumerate(columnNames) 
                         if X in partColumnNames]
        contextIdColumnIndex = next(iter(i for i, X in enumerate(columnNames) 
                                         if X == contextColumnName), None)
        if contextIdColumnIndex is None:
            contextIdColumn = None
        else:
            contextIdColumn = [X[contextIdColumnIndex].value for X in rows]
        recordIdColumnIndex = next(iter(i for i, X in enumerate(columnNames) 
                                         if X == recordIdColumnName), None)
        if recordIdColumnIndex is None:
            recordIdColumn = None
        else:
            recordIdColumn = [X[recordIdColumnIndex].value for X in rows]
        sampleIdColumnIndex = next(iter(i for i, X in enumerate(columnNames) 
                                         if X == sampleIdColumnName), None)
        if sampleIdColumnIndex is None:
            sampleIdColumn = None
        else:
            sampleIdColumn = [X[sampleIdColumnIndex].value for X in rows]
        records = \
            TabularMeasurementFactory.createFromList(targetColumns, 
                                                     conditionColumns, 
                                                     partIdColumns, 
                                                     contextIdColumn, 
                                                     recordIdColumn, 
                                                     sampleIdColumn)
        self.regularizeMeasurements(records)
        
        experiment = BaseExperiment(0, globalEnvironment = globalEnvironment, 
                                    references = references)
        experiment.records = {X.ID: X for X in records}
        return experiment
    
    def createFromXtsvFile(self, xtsvFilename: str, 
                           targetTableNames: list[str], 
                           conditionTableNames: list[str], 
                           globalConditionNames: list[str], 
                           partTableNames: list[str] = None, 
                           contextTableName: str = None, 
                           sampleIdTableName: str = None, 
                           references: ReferenceList = None) -> BaseExperiment:
        """
        Create a BaseExperiment object from an XTSV file.

        Parameters
        ----------
        xtsvFilename : str
            The path to an XTSV file.
        targetTableNames : list[str]
            The name of the tables containing measurement targets.
        conditionTableNames : list[str]
            The name of the tables containing experimental conditions.
        globalConditionNames : list[str]
            The name of the tables containing global experimental conditions.
        partTableNames : list[str] or NoneType, optional
            The name of the tables containing the identity of associated 
            genetic parts.
            The default is None, i.e. no identity information is available.
        contextTableName : str or NoneType, optional
            The name of the table containing the identity of associated 
            genetic contexts.
            The default is None, i.e. no identity information is available.
        sampleIdTableName : str or NoneType, optional
            The name of the table containing the identity of associated 
            samples.  
            The default is None, i.e. no sample information is available.
        references : ReferenceList or NoneType, optional
            A list of references to the part, or None if no known reference.
            The default is None.

        Returns
        -------
        BaseExperiment
            A BaseExperiment object holding the experimental records parsed 
            from the XTSV file.
        """
        file = XtsvFile(xtsvFilename)
        sections = file.parse()
        
        # Parse global environmental conditions
        globalEnvironment = BaseEnvironment()
        for section in sections:
            if section.name in globalConditionNames and \
               section.value is not None:
                globalEnvironment.conditions.add(
                    BaseMeasure(section.name, section.value.value,
                                section.value.unit or ''))
        
        # Parse experimental records
        tables = [Y for X in sections for Y in X.tables]
        targetTables = [X for X in tables if X.name in targetTableNames]
        conditionTables = [X for X in tables if X.name in conditionTableNames]
        partIdTables = [next(iter(Y for Y in tables if Y.name == X), None) 
                        for X in partTableNames]
        contextIdTable = next(iter(X for X in tables 
                                   if X.name == contextTableName), None)
        sampleIdTable = next(iter(X for X in tables 
                                  if X.name == sampleIdTableName), None)
        records = \
            TabularMeasurementFactory.createFromXtsv(targetTables, 
                                                     conditionTables, 
                                                     partIdTables, 
                                                     contextIdTable, 
                                                     sampleIdTable)
        self.regularizeMeasurements(records)
        
        experiment = BaseExperiment(0, globalEnvironment = globalEnvironment, 
                                    references = references)
        experiment.records = {X.ID: X for X in records}
        return experiment
