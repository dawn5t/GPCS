#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug  4 19:26:47 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Table import BaseTabularfile
from model.environment.EnvironmentCollection import EnvironmentList
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureCollection import MeasureList
from .GeneCollection import GeneList
from .Measurement import BaseMeasurement


class BaseMeasurementFactory:
    """
    The base class of factories for BaseMeasurement.
    """
    @staticmethod
    def createFromFile(dataFilename: str, genes: GeneList, 
                       environments: EnvironmentList, 
                       measures: MeasureList = None) \
                      -> list[BaseMeasurement]:
        """
        Create a BaseMeasurement object from a data file.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the measured quantities.
        genes : GeneList
            A GeneList object holding the ordered genetic materials.
        environments : EnvironmentList
            A EnvironmentList object holding the ordered environmental 
            conditions.
        measures : MeasureList or NoneType, optional
            A MeasureList object holding the details about ordered measured 
            quantities, or None if the measures shall be directly read from 
            the table file.
            The default is None.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects.
        """
        dataFile = BaseTabularfile(dataFilename)
        columnNames = dataFile.columnNames()
        missingColumnNames = [X 
                              for X in ('ID', 'name', 'value', 'unit', 
                                        'sample', 'gene', 'environment') 
                              if X not in columnNames]
        if len(missingColumnNames) > 0:
            raise ValueError('missing column "{}" in data file "{}"'.
                             format(', '.join(missingColumnNames), 
                                    dataFilename))
        if 'measure' in columnNames:
            measureColumnIndex = columnNames.index('measure')
        else:
            measureColumnIndex = None
        nameColumnIndex = columnNames.index('name')
        valueColumnIndex = columnNames.index('value')
        unitColumnIndex = columnNames.index('unit')
        sampleColumnIndex = columnNames.index('sample')
        geneColumnIndex = columnNames.index('gene')
        environmentColumnIndex = columnNames.index('environment')
        
        measurements = dataFile.getIdentifiableRows('ID')
        return [BaseMeasurement(ID, 
                                measures[values[measureColumnIndex]] 
                                if measureColumnIndex is not None 
                                else BaseMeasure(values[nameColumnIndex], 
                                                 values[valueColumnIndex], 
                                                 values[unitColumnIndex]), 
                                str(values[sampleColumnIndex]), 
                                None if values[geneColumnIndex] == 'None' 
                                else genes[values[geneColumnIndex]], 
                                None if values[environmentColumnIndex]=='None' 
                                else 
                                environments[values[environmentColumnIndex]]) 
                for ID, values in measurements.items()]
    
    @staticmethod
    def dumpToFile(measurements: list[BaseMeasurement], dataFilename: str)\
                      -> (MeasureList, GeneList, EnvironmentList):
        """
        Write experimental results to a data file (TSV).

        Parameters
        ----------
        measurements: list[BaseMeasurement]
            A list of BaseMeasurement objects.
        dataFilename : str
            Path to write the records.
        environments : dict[int, BaseEnvironment]
            A dictionary of integers pointing to BaseEnvironment objects 
            holding the environmental conditions.

        Returns
        -------
        (MeasureList, GeneList, list[BaseEnvironment])
            A tuple of the following items:
                - A MeasureList object holding the unique and ordered measured 
                  quantities.
                - A GeneList object holding the unique and ordered genetic 
                  materials.
                - A EnvironmentList object holding the unique and ordered 
                  environmental conditions.
        """
        dataFile = open(dataFilename, 'w')
        
        measures = MeasureList([X.result for X in measurements])
        genes = GeneList([X.gene for X in measurements if X.gene is not None])
        environments = EnvironmentList([X.environment for X in measurements])
        
        dataFile.write('ID\tmeasure\tname\tvalue\tunit\t'
                       'sample\tgene\tenvironment\n')
        dataFile.write('\n'.join('{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}'.
                                 format(X.ID, measures.index(X.result), 
                                        X.result.name, X.result.value, 
                                        X.result.unit, X.sampleID, 
                                        'None' if X.gene is None 
                                        else genes.index(X.gene), 
                                        'None' if X.environment is None 
                                        else environments.index(X.environment))
                                for X in measurements))
        dataFile.close()
        
        return (measures, genes, environments)
