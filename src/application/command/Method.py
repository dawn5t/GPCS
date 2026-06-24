#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  2 13:00:52 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import MethodDB
from infrastructure.localization.Message import MessageTranslation
from model.method.MethodException import MethodNotFoundException
from model.method.MethodRepository import BaseMethodRepository
from model.method.Operation import BaseOperation, BaseOperatingStep
from .Command import BaseCommand, MetadataEntry, Reference
from .Result import BaseCommandResult


class OperatingStep:
    """
    The container class holding an operating step in a method.
    """
    def __init__(self, name: str, description: str):
        """
        Initialize an OperatingStep object.
        
        Parameters
        ----------
        name : str, optional
            A string representing the name of the operation. 
        description : str, optional
            A string representing the descriptive text of the operation. 
        """
        self.name = name
        self.description = description

class MethodCommand(BaseCommand):
    """
    The service class for modifying experimental methods.
    """
    def __init__(self, config = None):
        """
        Initialize a MethodCommand object.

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
        database = MethodDB(self.config.staticResource)
        self.repository = BaseMethodRepository(database)
    
    def metadata(self, ID: int = None) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadata()
        """
        if ID is None:
            return self.metadataSpecification()
        
        try:
            method = self.repository.retrieveByID(ID)
        except MethodNotFoundException:
            return []
        
        metadata = self.metadataSpecification()
        for metadataEntry in metadata:
            if metadataEntry.argumentName == 'name':
                metadataEntry.defaultValue = method.name
            elif metadataEntry.argumentName == 'date':
                metadataEntry.defaultValue = str(method.date)
            elif metadataEntry.argumentName == 'author':
                metadataEntry.defaultValue = method.author
        return metadata
    
    def metadataSpecification(self) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadataSpecification()
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        return [MetadataEntry(1, 'name', _('method name'), str, True, ''), 
                MetadataEntry(2, 'date', _('date'), str, True, ''), 
                MetadataEntry(3, 'author', _('author'), str, True, '')]
    
    def update(self, ID: int, metadata: dict[int, object], 
               references: list[Reference] = None, 
               operations: list[OperatingStep] = None) -> BaseCommandResult:
        """
        Overrides BaseCommand.update().
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        
        result = BaseCommandResult()
        if not self.validMetadata(metadata):
            return result
        
        method = self.repository.retrieveByID(ID)
        if method is None:
            result.setItemNotFound(ID, 'Method')
            return result
        
        try:
            matchedMetadata = self._parseMetadata(metadata)
            method.name = matchedMetadata.get('name', method.name)
            if 'date' in matchedMetadata:
                method.date = self._parseDate(matchedMetadata.get('date'))
            method.author = matchedMetadata.get('author', method.author)
            
            if operations is not None:
                method.operation = \
                    BaseOperation([BaseOperatingStep(X.name, X.description) 
                                   for X in operations])
            if references is not None:
                method.references = self._parseReferences(references)
        except Exception as e:
            result.setMessage(_('method updating failed: {}').format(e))
        
        try:
            if self.repository.deposit(method) > 0:
                result.setSuccessful()
        except Exception as e:
            result.setMessage(_('method updating failed: {}').format(e))
        
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Overrides BaseCommand.remove().
        """
        try:
            self.repository.discard(ID)
        except MethodNotFoundException:
            return False
        return True
