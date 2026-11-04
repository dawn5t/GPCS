#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  2 13:00:52 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from infrastructure.localization.Message import MessageTranslation
from model.part.PartException import PartNotFoundException
from model.part.PartRepository import BasePartRepository
from model.part.Sequence import PartSequence
from .Command import BaseCommand, MetadataEntry, Reference
from .Result import BaseCommandResult


class PartCommand(BaseCommand):
    """
    The service class for modifying genetic parts.
    """
    def __init__(self, config = None):
        """
        Initialize a PartCommand object.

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
        database = PartDB(self.config.staticResource)
        self.repository = BasePartRepository(database)
    
    def metadata(self, ID: int = None) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadata()
        """
        if ID is None:
            return self.metadataSpecification()
        
        try:
            part = self.repository.retrieveByID(ID)
        except PartNotFoundException:
            return []
        
        metadata = self.metadataSpecification()
        for metadataEntry in metadata:
            if metadataEntry.argumentName == 'name':
                metadataEntry.defaultValue = part.name
            elif metadataEntry.argumentName == 'note':
                metadataEntry.defaultValue = part.note
            elif metadataEntry.argumentName == 'functionality':
                metadataEntry.defaultValue = part.functionality.name
            elif metadataEntry.argumentName == 'sequence':
                metadataEntry.defaultValue = part.sequence.sequence
            elif metadataEntry.argumentName == 'startPosition':
                metadataEntry.defaultValue = part.sequence.start
            elif metadataEntry.argumentName == 'insertStartPosition':
                metadataEntry.defaultValue = part.sequence.insertStart
            elif metadataEntry.argumentName == 'insertStopPosition':
                metadataEntry.defaultValue = part.sequence.insertStop
        return metadata
    
    def metadataSpecification(self) -> list[MetadataEntry]:
        """
        Overrides BaseCommand.metadataSpecification()
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        return [MetadataEntry(1, 'name', _('part name'), str, True, ''), 
                MetadataEntry(2, 'functionality', 
                              _('functionality of the part'), str, True, ''), 
                MetadataEntry(3, 'sequence', 
                              _('sequence of the part'), str, True, ''), 
                MetadataEntry(4, 'startPosition', 
                              _('start position of the part'), 
                              int, False, 0), 
                MetadataEntry(5, 'insertStartPosition', 
                              _('start position of the insert fragment'), 
                              int, False, 0), 
                MetadataEntry(6, 'insertStopPosition', 
                              _('stop position of the insert fragment'), 
                              int, False, None), 
                MetadataEntry(7, 'note',
                              _('text note for the part'), str, False, '')]
    
    def update(self, ID: int, metadata: dict[int, object], 
               references: list[Reference] = None) -> BaseCommandResult:
        """
        Overrides BaseCommand.update().
        """
        result = BaseCommandResult()
        if not self.validMetadata(metadata):
            return result
        
        part = self.repository.retrieveByID(ID)
        if part is None:
            result.setItemNotFound(ID, 'Part')
            return result
        
        matchedMetadata = self._parseMetadata(metadata)
        part.name = matchedMetadata.get('name', part.name)
        part.note = matchedMetadata.get('note', part.note)
        if 'functionality' in matchedMetadata:
            part.functionality.name = matchedMetadata['functionality']
        if 'sequence' in matchedMetadata:
            part.sequence.updateSequence(matchedMetadata['sequence'])
        if 'startPosition' in matchedMetadata:
            part.sequence.start = matchedMetadata['startPosition']
        if 'insertStartPosition' in matchedMetadata:
            part.sequence.insertStart = matchedMetadata['insertStartPosition']
        if 'insertStopPosition' in matchedMetadata:
            part.sequence.insertStop = matchedMetadata['insertStopPosition']

        if references is not None:
            part.references = self._parseReferences(references)
        
        try:
            if self.repository.deposit(part) > 0:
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
        except PartNotFoundException:
            return False
        return True