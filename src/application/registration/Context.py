#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Sep 15 21:16:48 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ContextDB
from infrastructure.localization.Translation import BaseTranslation
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from model.context.ContextException import ContextNotFoundException
from model.context.ContextFactory import BaseContextFactory
from model.context.ContextRepository import BaseContextRepository
from .File import FileRegistration
from .Registration import BaseMetadataEntry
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
        self.config = config or BaseServiceConfig()
        self.repository = \
            BaseContextRepository(ContextDB(self.config.staticResource))
    
    def availableFormat(self) -> list:
        """
        Overrides FileRegistration.availableFormat()
        """
        return ['Genbank', 'Snapgene']
    
    def defaultSuffixes(self, formatName: str) -> list:
        """
        Overrides FileRegistration.defaultSuffixes()
        """
        if formatName == 'Genbank':
            return ['.gb', self.repeatedFileSuffix]
        elif formatName == 'Snapgene':
            return ['.dna', self.repeatedFileSuffix]
        else:
            return []
    
    def metadata(self, formatName: str) -> list[BaseMetadataEntry]:
        """
        Overrides FileRegistration.metadata()
        """
        _ = BaseTranslation(self.config.localizationOption).getTranslator()
        entries = [BaseMetadataEntry(1, 'host', 
                                     _('name of the species that provides '
                                       'the context'), 
                                     str, True, '')]
        if formatName == 'Genbank' or formatName == 'Snapgene':
            entries += [
                BaseMetadataEntry(2, 'name',  _('context name'), 
                                  str, True, ''), 
                BaseMetadataEntry(3, 'type', _('context type'), 
                                  str, False, 'replication'), 
                BaseMetadataEntry(4, 'startFeature', 
                                  _('name of the feature at the beginning of '
                                    'the context'), 
                                  str, False, ''), 
                BaseMetadataEntry(5, 'stopFeature', 
                                  _('name of the feature at the end of '
                                    'the context'), 
                                  str, False, ''), 
                BaseMetadataEntry(6, 'qualifierKey', 
                                  _('key of the qualifier specific to '
                                    'features'), 
                                  str, False, 'label'), 
                BaseMetadataEntry(7, 'referenceID', 
                                  _('unique identifier referred by '
                                    'the context'), 
                                  str, False, '')
            ]
        return entries
    
    def registerFileCombination(self, formatName: str, filenames: list[str], 
                                metadata: dict[int, object]) \
                               -> SingleRegistrationResult:
        """
        Overrides FileRegistration.registerFiles()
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
        result = SingleRegistrationResult(0)
        if metadata.get('name', '') == '':
            result.message = 'missing context name'
            return result
        if metadata.get('host', '') == '':
            result.message = 'missing host name'
            return result
        
        # Parse the reference
        referenceID = metadata.get('referenceID', '')
        if len(referenceID) > 0:
            references = ReferenceList([BaseReferenceFactory.
                                        createFromString(referenceID, 
                                                         self.config.
                                                         referenceOption)])
        else:
            references = None
        
        # Create a new context
        context = \
            BaseContextFactory.createFromSequenceFiles(
                filenames, fileFormat.lower(), metadata['type'], 
                metadata['host'], metadata['name'],
                metadata['startFeature'], metadata['stopFeature'], 
                metadata['qualifierKey'], references)
        
        # Deposit the genetic context into repository
        ID = self.repository.deposit(context)
        result.IDs = ID
        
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
