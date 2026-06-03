#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  2 13:00:52 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExperimentDB
from infrastructure.localization.Message import MessageTranslation
from model.experiment.ExperimentException import ExperimentNotFoundException
from model.experiment.ExperimentRepository import BaseExperimentRepository
from .Command import BaseCommand, MetadataEntry, Reference
from .Result import BaseCommandResult


class ExperimentCommand(BaseCommand):
    """
    The service class for modifying experimental datasets.
    """
    def __init__(self, config = None):
        """
        Initialize an ExperimentCommand object.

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
        database = ExperimentDB(self.config.staticResource)
        self.repository = BaseExperimentRepository(database)
    
    def metadata(self, ID: int = None) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadata()
        """
        if ID is None:
            return self.metadataSpecification()
        
        try:
            experiment = self.repository.retrieveByID(ID)
        except ExperimentNotFoundException:
            return []
        
        metadata = self.metadataSpecification()
        for metadataEntry in metadata:
            if metadataEntry.argumentName == 'name':
                metadataEntry.defaultValue = experiment.name
            elif metadataEntry.argumentName == 'date':
                metadataEntry.defaultValue = str(experiment.date)
            elif metadataEntry.argumentName == 'author':
                metadataEntry.defaultValue = experiment.author
            elif metadataEntry.argumentName == 'methodID':
                metadataEntry.defaultValue = experiment.methodID
        return metadata
    
    def metadataSpecification(self) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadataSpecification()
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        return [MetadataEntry(1, 'name', _('experiment name'), str, True, ''), 
                MetadataEntry(2, 'date', _('date'), str, True, ''), 
                MetadataEntry(3, 'author', _('author'), str, True, ''), 
                MetadataEntry(4, 'methodID', _('method ID'), int, False, None)]
    
    def update(self, ID: int, metadata: dict[int, object], 
               references: list[Reference] = None) -> BaseCommandResult:
        """
        Overrides BaseCommand.update().
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        
        result = BaseCommandResult()
        if not self.validMetadata(metadata):
            return result
        
        experiment = self.repository.retrieveByID(ID)
        if experiment is None:
            result.setItemNotFound(ID, 'Experiment')
            return result
        
        try:
            matchedMetadata = self._parseMetadata(metadata)
            experiment.name = matchedMetadata.get('name', experiment.name)
            if 'date' in matchedMetadata:
                experiment.date = self._parseDate(matchedMetadata.get('date'))
            experiment.author = matchedMetadata.get('author',experiment.author)
            experiment.methodID = matchedMetadata.get('methodID', 
                                                      experiment.methodID)
            if references is not None:
                experiment.references = self._parseReferences(references)
        except Exception as e:
            result.setMessage(_('experiment updating failed: {}').format(e))
        
        try:
            if self.repository.deposit(experiment) > 0:
                result.setSuccessful()
        except Exception as e:
            result.setMessage(_('experiment updating failed: {}').format(e))
        
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Overrides BaseCommand.remove().
        """
        try:
            self.repository.discard(ID)
        except ExperimentNotFoundException:
            return False
        return True
