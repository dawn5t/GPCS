#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:05:51 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import \
    ContextDB, ExperimentDB, PartDB
from infrastructure.localization.Translation import BaseTranslation
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from model.context.ContextRepository import BaseContextRepository
from model.experiment.ExperimentException import ExperimentNotFoundException
from model.experiment.ExperimentRepository import BaseExperimentRepository
from model.experiment.ExperimentFactory import BaseExperimentFactory
from model.part.PartRepository import BasePartRepository
from .File import FileRegistration
from .Registration import BaseMetadataEntry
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
        self.repository = \
            BaseExperimentRepository(ExperimentDB(self.config.staticResource))
        self.contextRepository = \
            BaseContextRepository(ContextDB(self.config.staticResource))
        self.partRepository = \
            BasePartRepository(PartDB(self.config.staticResource))
    
    def availableFormat(self) -> list:
        """
        Overrides FileRegistration.availableFormat()
        """
        return ['XTSV', 'CSV']
    
    def defaultSuffixes(self, formatName: str) -> list:
        """
        Overrides FileRegistration.defaultSuffixes()
        """
        if formatName == 'XTSV':
            return ['.xtsv']
        elif formatName == 'CSV':
            return ['.csv']
        else:
            return []
    
    def metadata(self, formatName: str) -> list[BaseMetadataEntry]:
        """
        Overrides FileRegistration.metadata()
        """
        _ = BaseTranslation(self.config.localizationOption).getTranslator()
        entries = [BaseMetadataEntry(1, 'name', _('experiment name'), 
                                     str, True, ''), 
                   BaseMetadataEntry(2, 'date', _('date'), str, True, ''), 
                   BaseMetadataEntry(3, 'author', _('author'), str, True, ''), 
                   BaseMetadataEntry(4, 'methodID', 
                                     _('method ID'), int, False, None)]
        if formatName == 'XTSV':
            entries += [
                BaseMetadataEntry(5, 'sampleIdSection', 
                                  _('section name for sample IDs'), 
                                  str, False, ''), 
                BaseMetadataEntry(6, 'targetSections', 
                                  _('section names for measurement targets'), 
                                  list, True, ['OD600']), 
                BaseMetadataEntry(7, 'partIdSections', 
                                  _('section names for genetic part IDs'), 
                                  list, False, []), 
                BaseMetadataEntry(9, 'contextIdSection', 
                                  _('section name for genetic context ID'), 
                                  str, True, 'Plasmid'), 
                BaseMetadataEntry(11, 'conditionSections', 
                                  _('section names for experimental '
                                    'conditions'), 
                                  list, False, ['Medium', 'Strain']), 
                BaseMetadataEntry(12, 'globalSections', 
                                  _('section names for global experimental '
                                    'conditions'), 
                                  list, False, ['Time'])
            ]
        if formatName == 'CSV':
            entries += [
                BaseMetadataEntry(14, 'recordIdColumn', 
                                  _('column name for record IDs'), 
                                  str, False, ''), 
                BaseMetadataEntry(15, 'sampleIdColumn', 
                                  _('column name for sample IDs'), 
                                  str, False, 'Sample'), 
                BaseMetadataEntry(16, 'targetColumns', 
                                  _('column names for measurement targets'), 
                                  list, True, ['OD600']), 
                BaseMetadataEntry(17, 'partIdColumns', 
                                  _('column names for genetic part IDs'), 
                                  list, False, []), 
                BaseMetadataEntry(19, 'contextIdColumn', 
                                  _('column name for genetic context ID'), 
                                  str, True, 'Plasmid'), 
                BaseMetadataEntry(21, 'conditionColumns', 
                                  _('column names for experimental '
                                    'conditions'), 
                                  list, False, ['Medium', 'Strain']), 
                BaseMetadataEntry(22, 'globalColumns', 
                                  _('column names for global experimental '
                                    'conditions'), 
                                  list, False, ['Time'])
            ]
        if formatName in ('XTSV', 'CSV'):
            entries += [
                BaseMetadataEntry(8, 'partIdByName', 
                                  _('search genetic parts by their names '
                                    'instead of IDs'), 
                                  bool, False, True), 
                BaseMetadataEntry(10, 'contextIdByName', 
                                  _('search genetic contexts by their names '
                                    'instead of IDs'), 
                                  bool, False, True), 
                BaseMetadataEntry(13, 'referenceID', 
                                  _('unique identifier referred by '
                                    'the experimental dataset'), 
                                  str, False, '')
            ]
        entries = sorted(entries, key = lambda X: X.ID)
        return entries
    
    def registerFiles(self, formatName: str, filenames: list[str], 
                      metadata: dict[int, object]) \
                     -> ExperimentFileRegistrationResult:
        """
        Overrides FileRegistration.registerFiles()
        """
        result = ExperimentFileRegistrationResult(0)
        
        if not self.validMetadata(metadata, formatName):
            return result
        
        matchedMetadata = self.parseMetadata(metadata, formatName)
        if formatName == 'XTSV' and len(filenames) > 0:
            result = self.registerXTSV(filenames[0], matchedMetadata)
        elif formatName == 'CSV' and len(filenames) > 0:
            result = self.registerCSV(filenames[0], matchedMetadata)
        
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
        
        # Resolve the reference
        referenceID = metadata.get('referenceID', '')
        if len(referenceID) > 0:
            references = ReferenceList([BaseReferenceFactory.
                                        createFromString(referenceID, 
                                                         self.config.
                                                         referenceOption)])
        else:
            references = None
        
        # Create a new experiment dataset
        factory = BaseExperimentFactory()
        if metadata['partIdByName']:
            factory.setPartMapper(self.partRepository)
        if metadata['contextIdByName']:
            factory.setContextMapper(self.contextRepository)
        experiment = factory.createFromXtsvFile(xtsvFilename, 
                                                metadata['targetSections'], 
                                                metadata['conditionSections'], 
                                                metadata['globalSections'], 
                                                metadata['partIdSections'], 
                                                metadata['contextIdSection'], 
                                                metadata['sampleIdSection'], 
                                                references)
        
        # Complete the rest meta-information for the dataset
        experiment.name = metadata['name']
        experiment.date = metadata['date']
        experiment.author = metadata['author']
        experiment.methodID = metadata['methodID']
        
        # Deposit the experiment dataset into repository
        ID = self.repository.deposit(experiment)
        result.ID = ID
        
        result.setSuccessful()
        return result
    
    def registerCSV(self, csvFilename: str, metadata: dict[str, object]) \
                   -> ExperimentFileRegistrationResult:
        """
        Register an experimental dataset from a CSV file.

        Parameters
        ----------
        csvFilename : str
            The path to a CSV file holding the experimental dataset.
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
        if metadata.get('targetColumns', '') == '':
            result.message = 'missing experimental targets in the CSV file'
            return result
        if metadata.get('contextIdColumn', '') == '':
            result.message = 'missing context identities in the CSV file'
            return result
        
        # Resolve the reference
        referenceID = metadata.get('referenceID', '')
        if len(referenceID) > 0:
            references = ReferenceList([BaseReferenceFactory.
                                        createFromString(referenceID, 
                                                         self.config.
                                                         referenceOption)])
        else:
            references = None
        
        # Create a new experiment dataset
        factory = BaseExperimentFactory()
        if metadata['partIdByName']:
            factory.setPartMapper(self.partRepository)
        if metadata['contextIdByName']:
            factory.setContextMapper(self.contextRepository)
        experiment = factory.createFromCsvFile(csvFilename, 
                                               metadata['targetColumns'], 
                                               metadata['conditionColumns'], 
                                               metadata['globalColumns'], 
                                               metadata['partIdColumns'], 
                                               metadata['contextIdColumn'], 
                                               metadata['recordIdColumn'], 
                                               metadata['sampleIdColumn'], 
                                               references)
        
        # Complete the rest meta-information for the dataset
        experiment.name = metadata['name']
        experiment.date = metadata['date']
        experiment.author = metadata['author']
        experiment.methodID = metadata['methodID']
        
        # Deposit the experiment dataset into repository
        ID = self.repository.deposit(experiment)
        result.ID = ID
        
        result.setSuccessful()
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Remove an experiment dataset of specified ID.

        Parameters
        ----------
        ID : int
            The identity of an experiment dataset to remove.

        Returns
        -------
        bool
            Whether the removal succeded.
        """
        try:
            self.repository.discard(ID)
        except ExperimentNotFoundException:
            return False
        return True
