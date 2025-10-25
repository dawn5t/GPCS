#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 14 21:17:35 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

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
        if recordIdTable is None:
            recordIDs = [str(i) for i in range(1, recordCount + 1)]
        else:
            recordIDs = [Y.value for X in recordIdTable.values for Y in X]
        
        # Gather measured quantities
        measurements: list[BaseMeasurement] = []
        recordIdMap: dict[str, str] = {}
        measurementID = 0
        for table in targetTables:
            cells = [Y for X in table.values for Y in X]
            for i, cell in enumerate(cells):
                measure = BaseMeasure(table.name, cell.value, 
                                      '' if cell.unit is None else cell.unit) 
                measurementID += 1
                measurements.append(BaseMeasurement(measurementID, measure))
                recordIdMap[measurementID] = recordIDs[i]
        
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
        contextMap: dict[str, int] = {}
        if contextIdTable is not None:
            cells = [Y for X in contextIdTable.values for Y in X]
            for i, cell in enumerate(cells):
                contextMap[recordIDs[i]] = cell.value
        
        # Gather part identities
        partsMap: dict[str, set[int]] = {}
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
