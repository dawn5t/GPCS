#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Sep 15 12:00:28 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from infrastructure.file.Table import BaseTabularfile
from .Gene import BaseGene
from .GeneCollection import GeneList


class GeneListFactory:
    """
    The factory class for GeneList classes.
    """
    @staticmethod
    def createFromFile(dataFilename: str) -> GeneList:
        """
        Create a GeneList object from a data file.

        Parameters
        ----------
        dataFilename : str
            A string representing the path to a table (TSV) file containing 
            the measured quantities.

        Returns
        -------
        GeneList
            A new GeneList object.
        """
        return GeneList(GeneListFactory.readSourceGenes(dataFilename))

    @staticmethod
    def readSourceGenes(dataFilename: str) -> list[BaseGene]:
        """Read the physical rows before GeneList deduplicates their contents."""
        dataFile = BaseTabularfile(dataFilename)
        columnNames = dataFile.columnNames()
        missingColumnNames = [X for X in ('contextID', 'partIDs') 
                              if X not in columnNames]
        if len(missingColumnNames) > 0:
            raise ValueError('missing column "{}" in data file "{}"'.
                             format(', '.join(missingColumnNames), 
                                    dataFilename))
        
        contextIdColumnIndex = columnNames.index('contextID')
        partIDsColumnIndex = columnNames.index('partIDs')
        return [BaseGene(int(row[contextIdColumnIndex]), set(json.loads(row[partIDsColumnIndex])))
                for row in dataFile.getByRow(1)]
    
    @staticmethod
    def dumpToFile(genes: GeneList, dataFilename: str):
        """
        Write genes to a data file (TSV).

        Parameters
        ----------
        genes: GeneList
            A list of genetic materials to write to file.
        dataFilename : str
            Path to write the records.

        Returns
        -------
        None
        """
        dataFile = open(dataFilename, 'w')
        
        dataFile.write('contextID\tpartIDs\n')
        dataFile.write('\n'.join('{}\t{}'.format(X.contextID, 
                                                 json.dumps(list(X.partIDs))) 
                                 for X in genes))
        dataFile.close()
