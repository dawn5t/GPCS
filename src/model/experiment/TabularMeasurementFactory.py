#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 14 21:17:35 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Table import MeasuredValue
from infrastructure.file.XTSV import XtsvTable
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from .Gene import BaseGene
from .Measurement import BaseMeasurement
from .MeasurementFactory import BaseMeasurementFactory


class TabularMeasurementFactory(BaseMeasurementFactory):
    """
    The factory class for BaseMeasurement organized in tables.
    """
    @staticmethod
    def createFromList(targetColumns: dict[str, list[MeasuredValue]], 
                       conditionColumns: dict[str, list[MeasuredValue]], 
                       partIdColumns: list[list[object]] = None, 
                       contextIdColumn: list[object] = None, 
                       recordIdColumn: list[object] = None) \
                      -> list[BaseMeasurement]:
        """
        Create BaseMeasurement objects from tables containing measured values.

        Parameters
        ----------
        targetColumns : dict[str, list[MeasuredValue]]
            A dictionary of strings pointing to list of MeasuredValue objects 
            representing the name and the value of each measurement targets.
        conditionColumns : dict[str, list[MeasuredValue]]
            A dictionary of strings pointing to list of MeasuredValue objects 
            representing the name and the value of each experimental 
            conditions.
        partIdColumns : list[list[object]] or NoneType, optional
            A list of lists of objects representing the identity of associated 
            genetic parts for each measurement. The length of the outer list 
            equals to the number of measurements, and the length of the inner 
            list equals to the number of associated parts.
            The default is None, i.e. no identity information is available.
        contextIdColumn : list[list[object]] or NoneType, optional
            A list of lists of objects representing the identity of associated 
            genetic contexts for each measurement. The length of the outer list 
            equals to the number of measurements, and the length of the inner 
            list equals to the number of associated contexts.
            The default is None, i.e. no identity information is available.
        recordIdColumn : list[object] or NoneType, optional
            A list of objects containing the identity of each experimental 
            record. The length of the list equals to the number of records.
            The default is None, i.e. no identity information is available.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects holding the measurement results.
        """
        recordCount = min(len(X) for X in targetColumns.values())
        
        # Gather record idenetities
        if recordIdColumn is None or len(set(recordIdColumn)) < recordCount:
            # Invalid record IDs provided; use integer IDs instead
            recordIDs = [str(i) for i in range(1, recordCount + 1)]
        else:
            recordIDs = recordIdColumn
        
        # Gather measured quantities
        measurements: list[BaseMeasurement] = []
        recordIdMap: dict[str, str] = {}
        for i, name in enumerate(targetColumns.keys()):
            for j, value in enumerate(targetColumns[name]):
                measure = BaseMeasure(name, value.value, 
                                      '' if value.unit is None else value.unit) 
                measurementID = '{}_{}'.format(recordIDs[j], i + 1)
                measurements.append(BaseMeasurement(measurementID, measure))
                recordIdMap[measurementID] = recordIDs[j]
        
        # Gather environmental conditions
        conditionMap: dict[str, set[BaseMeasure]] = {}
        for name, column in conditionColumns.items():
            for i, value in enumerate(column):
                measure = BaseMeasure(name, value.value, 
                                      '' if value.unit is None else value.unit) 
                if recordIDs[i] not in conditionMap:
                    conditionMap[recordIDs[i]] = set()
                conditionMap[recordIDs[i]].add(measure)
        
        # Gather context identities
        contextMap: dict[str, object] = {}
        if contextIdColumn is not None:
            for i, value in enumerate(contextIdColumn):
                contextMap[recordIDs[i]] = value
        
        # Gather part identities
        partsMap: dict[str, set[object]] = {}
        if partIdColumns is not None:
            for column in partIdColumns:
                for i, value in enumerate(column):
                    if recordIDs[i] not in partsMap:
                        partsMap[recordIDs[i]] = set()
                    partsMap[recordIDs[i]].add(value)
        
        # Associate measured quantities with parts and experimental conditions
        for measurement in measurements:
            recordID = recordIdMap[measurement.ID]
            if recordID in contextMap and contextMap[recordID] is not None:
                partIDs = partsMap.get(recordID, set())
                measurement.gene = BaseGene(contextMap[recordID], partIDs)
            measurement.environment = BaseEnvironment(conditionMap[recordID])
        
        return measurements
    
    @staticmethod
    def createFromXtsv(targetTables: list[XtsvTable], 
                       conditionTables: list[XtsvTable], 
                       partIdTables: list[XtsvTable] = None, 
                       contextIdTable: XtsvTable = None, 
                       recordIdTable: XtsvTable = None) \
                      -> list[BaseMeasurement]:
        """
        Create BaseMeasurement objects from XTSV tables.

        Parameters
        ----------
        targetTables : list[XtsvTable]
            A list of XtsvTable objects containing the measurement targets.
        conditionTables : list[XtsvTable]
            A list of XtsvTable objects containing experimental conditions.
        partIdTables : list[XtsvTable] or NoneType, optional
            A list of XtsvTable objects containing the identity of associated 
            genetic parts.
            The default is None, i.e. no identity information is available.
        contextIdTable : XtsvTable or NoneType, optional
            An XtsvTable object containing the identity of associated genetic 
            context.
            The default is None, i.e. no identity information is available.
        recordIdTable : XtsvTable or NoneType, optional
            An XtsvTable object containing the identity of each experimental 
            record.
            The default is None, i.e. no identity information is available.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects holding the measurement results.
        """
        recordCount = max(X.rowCount() * X.columnCount() for X in targetTables)
        
        # Gather record idenetities
        recordIDs = None
        if recordIdTable is not None:
            recordIDs = [Y.value for X in recordIdTable.values for Y in X]
            if len(set(recordIDs)) < len(recordIDs):
                recordIDs = None
        if recordIDs is None:
            # Invalid record IDs provided; use integer IDs instead
            recordIDs = [str(i) for i in range(1, recordCount + 1)]
        
        # Gather measured quantities
        measurements: list[BaseMeasurement] = []
        recordIdMap: dict[str, str] = {}
        measurementID = 0
        for i, table in enumerate(targetTables):
            cells = [Y for X in table.values for Y in X]
            for j, cell in enumerate(cells):
                measure = BaseMeasure(table.name, cell.value, 
                                      '' if cell.unit is None else cell.unit) 
                measurementID = '{}_{}'.format(recordIDs[j], i + 1)
                measurements.append(BaseMeasurement(measurementID, measure))
                recordIdMap[measurementID] = recordIDs[j]
        
        # Gather environmental conditions
        conditionMap: dict[str, set[BaseMeasure]] = {}
        for table in conditionTables:
            cells = [Y for X in table.values for Y in X]
            for i, cell in enumerate(cells):
                measure = BaseMeasure(table.name, cell.value, 
                                      '' if cell.unit is None else cell.unit)
                if recordIDs[i] not in conditionMap:
                    conditionMap[recordIDs[i]] = set()
                conditionMap[recordIDs[i]].add(measure)
        
        # Gather context identities
        contextMap: dict[str, object] = {}
        if contextIdTable is not None:
            cells = [Y for X in contextIdTable.values for Y in X]
            for i, cell in enumerate(cells):
                contextMap[recordIDs[i]] = cell.value
        
        # Gather part identities
        partsMap: dict[str, set[object]] = {}
        if partIdTables is not None:
            for table in partIdTables:
                cells = [Y for X in table.values for Y in X]
                for i, cell in enumerate(cells):
                    if recordIDs[i] not in partsMap:
                        partsMap[recordIDs[i]] = set()
                    partsMap[recordIDs[i]].add(cell.value)
        
        # Associate measured quantities with parts and experimental conditions
        for measurement in measurements:
            recordID = recordIdMap[measurement.ID]
            if recordID in contextMap and contextMap[recordID] is not None:
                partIDs = partsMap.get(recordID, set())
                measurement.gene = BaseGene(contextMap[recordID], partIDs)
            measurement.environment = BaseEnvironment(conditionMap[recordID])
        
        return measurements
