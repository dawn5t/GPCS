#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Sep 15 21:16:48 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ContextDB, PartDB
from infrastructure.localization.Message import MessageTranslation
from model.context.ContextException import ContextNotFoundException
from model.context.ContextFactory import BaseContextFactory
from model.context.ContextRepository import BaseContextRepository
from model.part.PartRepository import BasePartRepository
from .File import FileRegistration
from .Registration import MetadataEntry
from .Result import SingleRegistrationResult


class ContextFileRegistration(FileRegistration):
    """
    The service class for registering genetic contexts from files.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a ContextFileRegistration object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        super().__init__(config, 'context')
        self.repository = \
            BaseContextRepository(ContextDB(self.config.staticResource))
        self.partRepository = \
            BasePartRepository(PartDB(self.config.staticResource))
    
    def metadataSpecification(self, formatName: str) -> list[MetadataEntry]:
        """
        Overrides BaseRegistration.metadataSpecification()
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        entries = [MetadataEntry(1, 'host', 
                                 _('name of the species that provides '
                                   'the context'), 
                                 str, True, '')]
        if formatName == 'Genbank' or formatName == 'Snapgene':
            entries += [
                MetadataEntry(2, 'name',  _('context name'), str, True, ''), 
                MetadataEntry(3, 'type', _('context type'), 
                              str, False, 'replication'), 
                MetadataEntry(4, 'startFeature', 
                              _('name of the feature at the beginning of '
                                'the context'), 
                              str, False, ''), 
                MetadataEntry(5, 'stopFeature', 
                              _('name of the feature at the end of '
                                'the context'), 
                              str, False, ''), 
                MetadataEntry(6, 'qualifierKey', 
                              _('key of the qualifier specific to features'), 
                              str, False, 'label'), 
                MetadataEntry(7, 'referenceID', 
                              _('unique identifier referred by the context'), 
                              str, False, '')
            ]
        return entries
    
    def registerFileCombination(self, formatName: str, filenames: list[str], 
                                metadata: dict[int, object]) \
                               -> SingleRegistrationResult:
        """
        Overrides FileRegistration.registerFileCombination()
        """
        result = SingleRegistrationResult(0)
        
        if not self.validMetadata(metadata, formatName):
            return result
        
        matchedMetadata = self.parseMetadata(metadata, formatName)
        if formatName in ('Genbank', 'Snapgene') and len(filenames) > 0:
            result = self.registerSequenceFiles(filenames, formatName, 
                                                matchedMetadata)
        
        return result
    
    def registerSequenceFiles(self, filenames: list[str], fileFormat: str, 
                              metadata: dict[str, object]) \
                             -> SingleRegistrationResult:
        """
        Register a genetic context from one or multiple sequence files.

        Parameters
        ----------
        filenames : list[str]
            A list of paths to the sequence files, each containing 
            the sequence and annotations of a genetic context.
        fileFormat : str
            The format of the sequence file.
        metadata : dict[str, object]
            A dict of key-value pairs representing IDs and values of 
            the required meta-information about the file.

        Returns
        -------
        SingleRegistrationResult
            The result of registration.
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        
        result = SingleRegistrationResult(0)
        if metadata.get('name', '') == '':
            result.message = _('missing context name')
            return result
        if metadata.get('host', '') == '':
            result.message = _('missing host name')
            return result
        
        # Parse the reference
        try:
            references = self.parseReferences(metadata.get('referenceID', ''))
        except Exception as e:
            result.message = _('invalid reference: {}').format(e)
            return result
        
        # Create a new context
        try:
            context = \
                BaseContextFactory.createFromSequenceFiles(
                    filenames, fileFormat.lower(), metadata['type'], 
                    metadata['host'], metadata['name'],
                    metadata['startFeature'], metadata['stopFeature'], 
                    metadata['qualifierKey'], self.partRepository, references)
        except Exception as e:
            result.message = _('context creation failed: {}').format(e)
            return result
        
        # Deposit the genetic context into repository
        ID = self.repository.deposit(context)
        result.ID = ID
        
        result.setSuccessful()
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Remove a genetic context of specified ID.

        Parameters
        ----------
        ID : int
            The identity of a genetic context to remove.

        Returns
        -------
        bool
            Whether the removal succeded.
        """
        try:
            self.repository.discard(ID)
        except ContextNotFoundException:
            return False
        return True
