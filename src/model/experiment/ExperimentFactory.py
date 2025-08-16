#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug 16 16:39:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.XTSV import XtsvFile
from .Experiment import BaseExperiment
from .TabularMeasurementFactory import TabularMeasurementFactory


class BaseExperimentFactory:
    """
    The base class of factories for BaseExperiment.
    """
    @staticmethod
    def createFromXtsvFile(xtsvFilename: str, targetTableNames: list[str], 
                           conditionTableNames: list[str], 
                           partIdTableName: str = None,
                           recordIdTableName: str = None) -> BaseExperiment:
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
        partIdTableName : str or NoneType, optional
            The name of the table containing the identity of associated 
            genetic parts.
            The default is None, i.e. no identity information is available.
        recordIdTableName : str or NoneType, optional
            The name of the table containing the identity of each experimental  
            records.
            The default is None, i.e. no identity information is available.

        Returns
        -------
        BaseExperiment
            A BaseExperiment object holding the experimental records parsed 
            from the XTSV file.
        """
        file = XtsvFile(xtsvFilename)
        sections = file.parse()
        tables = [Y for X in sections for Y in X.tables]
        targetTables = [X for X in tables if X.name in targetTableNames]
        conditionTables = [X for X in tables if X.name in conditionTableNames]
        partIdTable = next(iter(X for X in tables 
                                if X.name == partIdTableName), None)
        recordIdTable = next(iter(X for X in tables 
                                  if X.name == recordIdTableName), None)
        
        experiment = BaseExperiment(0)
        experiment.records = \
            TabularMeasurementFactory.createFromXtsv(targetTables, 
                                                     conditionTables, 
                                                     partIdTable, 
                                                     recordIdTable)
        return experiment
