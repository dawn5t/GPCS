#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  2 13:00:52 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ContextDB
from infrastructure.localization.Message import MessageTranslation
from model.context.ContextException import ContextNotFoundException
from model.context.ContextRepository import BaseContextRepository
from .Command import BaseCommand, MetadataEntry, Reference
from .Result import BaseCommandResult


class ContextCommand(BaseCommand):
    """
    The service class for modifying genetic contexts.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a ContextCommand object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        super().__init__(config)
        database = ContextDB(self.config.staticResource)
        self.repository = BaseContextRepository(database)
    
    def metadata(self, ID: int = None) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadata()
        """
        if ID is None:
            return self.metadataSpecification()
        
        try:
            context = self.repository.retrieveByID(ID)
        except ContextNotFoundException:
            return []
        
        metadata = self.metadataSpecification()
        for metadataEntry in metadata:
            if metadataEntry.argumentName == 'host':
                metadataEntry.defaultValue = context.host
            elif metadataEntry.argumentName == 'name':
                metadataEntry.defaultValue = context.name
            elif metadataEntry.argumentName == 'type':
                metadataEntry.defaultValue = context.contextType
        return metadata
    
    def metadataSpecification(self) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadataSpecification()
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        return [MetadataEntry(1, 'host', 
                              _('name of the species that provides '
                                'the context'), 
                              str, True, ''), 
                MetadataEntry(2, 'name',  _('context name'), str, True, ''), 
                MetadataEntry(3, 'type', _('context type'), 
                              str, False, 'replication')]
    
    def update(self, ID: int, metadata: dict[int, object], 
               references: list[Reference] = None) -> BaseCommandResult:
        """
        Overrides BaseCommand.update().
        """
        result = BaseCommandResult()
        if not self.validMetadata(metadata):
            return result
        
        try:
            context = self.repository.retrieveByID(ID)
        except ContextNotFoundException:
            result.setItemNotFound(ID, 'Context')
            return result
        
        matchedMetadata = self._parseMetadata(metadata)
        context.contextType = matchedMetadata.get('contextType', 
                                                  context.contextType)
        context.host = matchedMetadata.get('host', context.host)
        context.name = matchedMetadata.get('name', context.name)
        
        if references is not None:
            context.references = self._parseReferences(references)
        
        try:
            if self.repository.deposit(context) > 0:
                result.setSuccessful()
        except Exception as e:
            result.setMessage(str(e))
        
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Overrides BaseCommand.remove().
        """
        try:
            self.repository.discard(ID)
        except ContextNotFoundException:
            return False
        return True
