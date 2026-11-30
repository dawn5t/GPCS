#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from collections.abc import Callable
from infrastructure.database.StaticResource import ExperimentDB
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.versioning.Datetime import Date
from model.environment.EnvironmentCollectionFactory import \
    EnvironmentListFactory
from model.environment.EnvironmentFactory import BaseEnvironmentFactory
from model.quantity.MeasureCollection import MeasureList
from .Experiment import BaseExperiment
from .ExperimentException import ExperimentNotFoundException
from .ExperimentSource import ExperimentSource, readExperimentSource
from .GeneCollectionFatory import GeneListFactory
from .MeasurementFactory import BaseMeasurementFactory


class ExperimentReader:
    """Load source objects without triggering relationship maintenance."""
    metaFilename = 'meta.txt'

    geneFilename = 'gene.tsv'

    environmentFilename = 'environment.tsv'

    globalEnvironmentFilename = 'global.tsv'

    measureFilename = 'measure.json'

    resultFilename = 'result.tsv'

    referenceFilename = 'reference.json'

    def __init__(self, database: ExperimentDB):
        """
        Initialize a ExperimentReader object.

        Parameters
        ----------
        database : ExperimentDB
            A database of experimental datasets.

        Returns
        -------
        None.
        """
        self.database = database

    def exists(self, ID: int) -> bool:
        """
        Determine if an experimental dataset of given identity already exists
        in the database

        Parameters
        ----------
        ID : int
            The identity of the experiment to search.

        Returns
        -------
        bool
            Whether the specified experiment exists.
        """
        return self.database.exists(ID)

    def retrieveByID(self, ID: int) -> BaseExperiment:
        """
        Retrieve an experimental dataset with given identity from database

        Parameters
        ----------
        ID : int
            The identity of an experimental dataset.

        Raises
        ------
        ExperimentNotFoundException
            Raised when the dataset of specified ID does not exist.

        Returns
        -------
        BaseExperiment
            A BaseExperiment object containing the parameter space
            for optimization.
        """
        if not self.exists(ID):
            raise ExperimentNotFoundException(ID)
        dataDir = self.database.dataDirectory(ID)

        # Read the metadata
        metaFile = BaseMetafile(os.path.join(dataDir, self.metaFilename))
        metaInformation = metaFile.get(['name', 'date', 'author', 'methodID'])
        experiment = BaseExperiment(ID, name = metaInformation['name'],
                                    date =
                                    Date.fromString(metaInformation['date']),
                                    author = metaInformation['author'],
                                    methodID =
                                    metaInformation.get('methodID','') or None)

        # Read the details about measured quantities
        measureFilename = os.path.join(dataDir, self.measureFilename)
        if os.path.isfile(measureFilename):
            with open(measureFilename, 'r') as measureFile:
                measures = MeasureList.fromJSON(measureFile.read())
        else:
            measures = None

        # Read the associated genes
        geneFilename = os.path.join(dataDir, self.geneFilename)
        genes = GeneListFactory.createFromFile(geneFilename)

        # Read the associated environmental conditions
        environmentFilename = os.path.join(dataDir, self.environmentFilename)
        environments = \
            EnvironmentListFactory.createFromWideTableFile(environmentFilename)

        # Read the meaurement results
        resultFilename = os.path.join(dataDir, self.resultFilename)
        experiment.records = \
            BaseMeasurementFactory.createFromFile(resultFilename, genes,
                                                  environments, measures)

        # Read the global environmental conditions
        globalFilename = os.path.join(dataDir, self.globalEnvironmentFilename)
        experiment.globalEnvironment = \
            BaseEnvironmentFactory.createFromLongTableFile(globalFilename)

        # Read the references
        referenceFilename = os.path.join(dataDir, self.referenceFilename)
        with open(referenceFilename, 'r') as referenceFile:
            references = ReferenceList.fromJSON(referenceFile.read())
        experiment.references = references

        return experiment

    def retrieveSourceByID(self, ID: int, chargeRow: Callable[[int], None]) -> ExperimentSource:
        """Return positional measurements and unresolved source evidence."""
        if not self.exists(ID):
            raise ExperimentNotFoundException(ID)
        return readExperimentSource(self.database.dataDirectory(ID), chargeRow)
