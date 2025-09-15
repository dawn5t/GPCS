#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:05:51 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import \
    ContextDB, ExperimentDB, PartDB
from model.context.ContextRepository import BaseContextRepository
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.experiment.ExperimentFactory import BaseExperimentFactory
from model.part.PartRepository import BasePartRepository
from .File import BaseMetadataEntry, FileRegistration
from .Result import BaseRegistrationResult


class ExperimentFileRegistrationResult(BaseRegistrationResult):
    """
    The container class for experiment file registration result.
    """
    def __init__(self, ID: int, successful = False, message = ''):
        """
        Initialize an ExperimentFileRegistrationResult object.

        Parameters
        ----------
        ID : int
            An integer representing the identity of the registered dataset, 
            required when retrieving them from the database.
        successful : bool, optional
            Whether the registration succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the registration.
            The default is an empty string.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID

class ExperimentFileRegistration(FileRegistration):
    """
    The service class for registering experimental datasets from files.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize an ExperimentRegistration object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        self.config = config or BaseServiceConfig()
        self.contextDB = ContextDB(self.config.staticResource)
        self.experimentDB = ExperimentDB(self.config.staticResource)
        self.partDB = PartDB(self.config.staticResource)
    
    def availableFormat(self) -> list:
        """
        Overrides FileRegistration.availableFormat()
        """
        return ['XTSV']
    
    def defaultSuffixes(self, formatName: str) -> list:
        """
        Overrides FileRegistration.defaultSuffixes()
        """
        if formatName == 'XTSV':
            return ['.xtsv']
        else:
            return []
    
    def metadata(self, formatName: str) -> list:
        """
        Overrides FileRegistration.metadata()
        """
        entries = [BaseMetadataEntry(1, 'name', 'name', str, True, '')]
        if formatName == 'XTSV':
            entries += [
                BaseMetadataEntry(2, 'recordIdSection', 
                                  'section name for record IDs', 
                                  str, False, ''), 
                BaseMetadataEntry(3, 'targetSections', 
                                  'section name for measurement targets', 
                                  list, True, []), 
                BaseMetadataEntry(4, 'partIdSections', 
                                  'section name for genetic part IDs', 
                                  list, False, []), 
                BaseMetadataEntry(5, 'contextIdSection', 
                                  'section name for genetic context ID', 
                                  str, True, ''), 
                BaseMetadataEntry(6, 'conditionSections', 
                                  'section name for experimental conditions', 
                                  list, False, [])
            ]
        return entries
    
    def registerFiles(self, formatName: str, filenames: list[str], 
                      metadata: dict[str, object]) \
                     -> ExperimentFileRegistrationResult:
        """
        Overrides FileRegistration.registerFiles()
        """
        result = ExperimentFileRegistrationResult(0)
        
        metadataEntries = self.metadata(formatName)
        if any(not any(ID == X.ID for X in metadataEntries) 
               for ID in metadata.keys()):
            return result
        
        matchedMetadata = {}
        for ID, value in metadata.items():
            for entry in metadataEntries:
                if entry.ID == ID:
                    matchedMetadata[entry.argumentName] = value
                    break
        
        if formatName == 'XTSV' and len(filenames) > 0:
            result = self.registerXTSV(filenames[0], matchedMetadata)
        
        return result
    
    def registerXTSV(self, xtsvFilename: str, metadata: dict[str, object]) \
                    -> ExperimentFileRegistrationResult:
        """
        Register an experimental dataset from an XTSV file.

        Parameters
        ----------
        xtsvFilename : str
            The path to an XTSV file holding the experimental dataset.
        metadata : dict[str, object]
            A dict of key-value pairs representing IDs and values of 
            the required meta-information about the file.

        Returns
        -------
        ExperimentFileRegistrationResult
            The result of registration.
        """
        result = ExperimentFileRegistrationResult(0)
        if metadata.get('name', '') == '':
            result.message = 'missing dataset name'
            return result
        if metadata.get('targetSections', '') == '':
            result.message = 'missing experimental targets in the XTSV file'
            return result
        if metadata.get('contextIdSection', '') == '':
            result.message = 'missing context identities in the XTSV file'
            return result
        
        # Create a new experiment dataset
        experiment = BaseExperimentFactory.createFromXtsvFile(
                                                xtsvFilename, 
                                                metadata['targetSections'], 
                                                metadata['conditionSections'], 
                                                metadata['partIdSections'], 
                                                metadata['contextIdSection'], 
                                                metadata['recordIdSection'])
        
        # Check for the validity of context identities
        contextRepository = BaseContextRepository(self.contextDB)
        nonexistentIDs = [X for X in experiment.associatedContext() 
                          if X is not None and not contextRepository.exists(X)]
        if len(nonexistentIDs) > 0:
            result.message = \
                'contexts of following identity not found in the database: {}'.\
                format(','.join(str(X) for X in nonexistentIDs))
            return result
        
        # Check for the validity of part identities
        partRepository = BasePartRepository(self.partDB)
        nonexistentIDs = [X for X in experiment.associatedParts() 
                          if X is not None and not partRepository.exists(X)]
        if len(nonexistentIDs) > 0:
            result.message = \
                'parts of following identity not found in the database: {}'.\
                format(','.join(str(X) for X in nonexistentIDs))
            return result
        
        # Deposit the experiment dataset into repository
        repository = BaseExperimentRepository(self.experimentDB)
        ID = repository.deposit(experiment)
        result.ID = ID
        
        result.setSuccessful()
        return result
