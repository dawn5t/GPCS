#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug  4 19:26:47 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Table import BaseTabularfile
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from .Gene import BaseGene
from .Measurement import BaseMeasurement


class BaseMeasurementFactory:
    """
    The base class of factories for BaseMeasurement.
    """
    @staticmethod
    def createFromFile(dataFilename: str, geneMap: dict[int, BaseGene], 
                       environmentMap: dict[int, BaseEnvironment]) \
                      -> list[BaseMeasurement]:
        """
        Create a BaseMeasurement object from a data file.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the measured quantities.
        geneMap : dict[int, BaseGene]
            A dictionary of integers pointing to BaseGene objects holding 
            the genetic materials.
        environmentMap : dict[int, BaseEnvironment]
            A dictionary of integers pointing to BaseEnvironment objects 
            holding the environmental conditions.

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
        nameColumnIndex = columnNames.index('name')
        valueColumnIndex = columnNames.index('value')
        unitColumnIndex = columnNames.index('unit')
        sampleColumnIndex = columnNames.index('sample')
        geneColumnIndex = columnNames.index('gene')
        environmentColumnIndex = columnNames.index('environment')
        
        measurements = dataFile.getIdentifiableRows('ID')
        return [BaseMeasurement(ID, 
                                BaseMeasure(values[nameColumnIndex], 
                                            values[valueColumnIndex], 
                                            values[unitColumnIndex]), 
                                str(values[sampleColumnIndex]), 
                                geneMap.get(values[geneColumnIndex], None), 
                                environmentMap.get(
                                    values[environmentColumnIndex], None)) 
                for ID, values in measurements.items()]
    
    @staticmethod
    def dumpToDataFile(measurements: list[BaseMeasurement], dataFilename: str)\
                      -> (list[BaseGene], list[BaseEnvironment]):
        """
        Write experimental results to a data file (TSV).

        Parameters
        ----------
        measurements: list[BaseMeasurement]
            A list of BaseMeasurement objects.
        dataFilename : str
            Path to write the records.
        environmentMap : dict[int, BaseEnvironment]
            A dictionary of integers pointing to BaseEnvironment objects 
            holding the environmental conditions.

        Returns
        -------
        (list[BaseGene], list[BaseEnvironment])
            A tuple of the following items:
                - A list of BaseGene objects holding the unique and ordered 
                  genetic materials.
                - A list of BaseEnvironment objects holding the unique and 
                ordered environmental conditions.
        """
        dataFile = open(dataFilename, 'w')
        
        genes = [X.gene for X in measurements if X.gene is not None]
        uniqueGenes = sorted(set(genes), key = lambda X: genes.index(X))
        
        environments = [X.environment for X in measurements]
        uniqueEnvironments = sorted(set(environments), 
                                    key = lambda X: environments.index(X))
        
        dataFile.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
        dataFile.write('\n'.join('{}\t{}\t{}\t{}\t{}\t{}\t{}'.
                                 format(X.ID, X.result.name, X.result.value, 
                                        X.result.unit, X.sampleID, 
                                        None if X.gene is None 
                                        else uniqueGenes.index(X.gene), 
                                        uniqueEnvironments.
                                        index(X.environment))
                                for X in measurements))
        dataFile.close()
        return (uniqueGenes, uniqueEnvironments)
