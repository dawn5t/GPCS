#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 28 17:20:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from application.maintenance.RelationshipBatch import batchedRelationships
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from infrastructure.localization.Message import MessageTranslation
from model.part.PartException import PartNotFoundException
from model.part.PartFactory import BasePartFactory
from model.part.PartRepository import BasePartRepository
from .File import FileRegistration
from .Registration import MetadataEntry, BaseRegistration
from .Result import SingleRegistrationResult, MultipleRegistrationResult


class PartRegistration(BaseRegistration):
    """
    The service class for registering genetic parts.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a PartRegistration object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        super().__init__(config, 'part')
        self.repository = \
            BasePartRepository(PartDB(self.config.staticResource))
    
    def availableFunctionality(self) -> list[str]:
        """
        Get the name of available part functionalities.

        Returns
        -------
        list[str]
            A list of strings representing the name of part functionalities 
            that can be associated to registered parts.
        """
        return BasePartFactory.availableFunctionality()
    
    def metadataSpecification(self, formatName: str) -> list[MetadataEntry]:
        """
        Overrides BaseRegistration.metadataSpecification()
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        entries = [MetadataEntry(1, 'name', _('part name'), str, True, ''), 
                   MetadataEntry(2, 'sequence', _('full sequence'), 
                                 str, True, ''), 
                   MetadataEntry(3, 'functionality', 
                                 _('functionality of the part'), 
                                 str, True, ''), 
                   MetadataEntry(4, 'startPosition', 
                                 _('start position of the part'), 
                                 int, False, 0), 
                   MetadataEntry(5, 'insertStartPosition', 
                                 _('start position of the insert fragment'), 
                                 int, False, 0), 
                   MetadataEntry(6, 'insertStopPosition', 
                                 _('stop position of the insert fragment'), 
                                 int, False, None), 
                   MetadataEntry(8, 'note', 
                                 _('text note for the part'), str, False, ''), 
                   MetadataEntry(9, 'referenceID', 
                                 _('unique identifier referred by the part'), 
                                 str, False, '')
        ]
        return entries
    
    def register(self, metadata: dict[int,object]) -> SingleRegistrationResult:
        """
        Register a genetic part.

        Parameters
        ----------
        metadata : dict[int, object]
            A dict of key-value pairs representing IDs and values of 
            the required meta-information about the part.
        sequence : str
            A string representing the biological sequence of the part.

        Returns
        -------
        SingleRegistrationResult
            The result of registration.
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        
        result = SingleRegistrationResult(0)
        if not self.validMetadata(metadata, ''):
            return result
        
        # Check for mandatory fields
        metadata = self.parseMetadata(metadata, 'INPUT')
        name = metadata.get('name', '')
        if len(name) == 0:
            result.message = _('missing part name')
            return result
        functionality = metadata.get('functionality', '')
        if functionality not in BasePartFactory.availableFunctionality():
            result.message = _('invalid part functionliaty')
            return result
        sequence = metadata.get('sequence', '')
        if len(sequence) == 0:
            result.message = _('sequence cannot be empty')
            return result
        
        # Parse the reference
        try:
            references = self.parseReferences(metadata.get('referenceID', ''))
        except Exception as e:
            result.message = _('invalid reference: {}').format(e)
            return result
        
        # Create a new part
        try:
            part = BasePartFactory.createFromSequence(
                                            functionality, name, 
                                            metadata['sequence'], 
                                            metadata['note'], 
                                            metadata['startPosition'], 
                                            metadata['insertStartPosition'], 
                                            metadata['insertStopPosition'], 
                                            references)
        except Exception as e:
            result.message = _('part creation failed: {}').format(e)
            return result
        
        # Deposit the method into repository
        ID = self.repository.deposit(part)
        result.ID = ID
        
        result.setSuccessful()
        return result

    @batchedRelationships
    def registerSequences(self, functionality: str, names: list[str], 
                          sequences: list[str], notes: list[str] = None, 
                          startPositions: list[int] = None,
                          insertStartPositions: list[int] = None, 
                          insertStopPositions: list[int] = None, 
                          referenceIDs: list[str] = None) \
                         -> MultipleRegistrationResult:
        """
        Register a list of genetic parts by their sequences.

        Parameters
        ----------
        functionality : str
            A string of indicating the functionality of the parts to register.
        names : list[str]
            A list of strings representing the name of each part.
        notes : list[str] or NoneType, optional
            A list of strings representing the text note of each part.
        sequences : list[str]
            A list of strings representing the sequence of each part.
            The length of the list must equal to the length of **names**.
        startPositions : list[int] or NoneType, optional
            A list of integers representing the conventional start site 
            (+1 position) along each sequence in **sequences** (0-based), or 
            None if the first character in each sequence is its start site.
            The default is None.
        insertStartPositions : list[int] or NoneType, optional
            A list of integers representing the start position of insert 
            fragment along each sequence in **sequences** (0-based), or 
            None if the insert fragment begins at the first character.
            The default is None.
        insertStopPositions : list[int] or NoneType, optional
            A list of integers representing the stop position of insert 
            fragment along each sequence in **sequences** (0-based), or 
            None if the insert fragment ends at the last character.
            The default is None.
        referenceIDs : list[str] or NoneType, optional
            A list of string representing the unique identifier referred by 
            each sequence in **sequence**, or NoneType if no reference is 
            available.
            The default is None.

        Returns
        -------
        PartsRegistrationResult
            The result of registration.
        """
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        
        result = MultipleRegistrationResult([])
        if functionality not in BasePartFactory.availableFunctionality():
            result.message = _('invalid part functionliaty')
            return result
        
        # Parse the reference
        try:
            referenceLists = [self.parseReferences(X) for X in referenceIDs]
        except Exception as e:
            result.message = _('invalid reference: {}').format(e)
            return result
        
        # Create new genetic parts
        if startPositions is None:
            startPositions = [0] * len(sequences)
        if referenceIDs is None:
            referenceIDs = [None] * len(sequences)
        try:
            parts = [BasePartFactory.createFromSequence(functionality, name, 
                                                        sequence, note, start, 
                                                        insertStart,insertStop,
                                                        references) 
                     for name, note, sequence, start, 
                         insertStart, insertStop, references in 
                         zip(names, notes, sequences, startPositions, 
                             insertStartPositions, insertStopPositions, 
                             referenceLists)]
        except Exception as e:
            result.message = _('part creation failed: {}').format(e)
            return result
        
        # Deposit the parts into repository
        result.IDs = [self.repository.deposit(X) for X in parts]
        
        result.setSuccessful()
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Remove a genetic part of specified ID.

        Parameters
        ----------
        ID : int
            The identity of a genetic part to remove.

        Returns
        -------
        bool
            Whether the removal succeded.
        """
        try:
            self.repository.discard(ID)
        except PartNotFoundException:
            return False
        return True

class PartFileRegistration(PartRegistration, FileRegistration):
    """
    The service class for registering genetic parts from files.
    """
    def metadataSpecification(self, formatName: str) -> list[MetadataEntry]:
        """
        Overrides PartRegistration.metadataSpecification()
        """
        if formatName not in ('Genbank', 'Snapgene'):
            return super().metadataSpecification(formatName)
        
        _ = MessageTranslation(self.config.localizationOption).getTranslator()
        entries = [MetadataEntry(1, 'name', _('part name'), str, True, '')]
        if formatName == 'Genbank' or formatName == 'Snapgene':
            entries += [
                MetadataEntry(2, 'qualifierKey', 
                              _('key of the qualifier specific to the part'), 
                                  str, False, 'label'), 
                MetadataEntry(3, 'functionality', 
                              _('functionality of the part'), 
                              str, True, ''), 
                MetadataEntry(4, 'startPosition', 
                              _('start position of the part'), 
                              int, False, 0), 
                MetadataEntry(5, 'insertStartPosition', 
                              _('start position of the insert fragment'), 
                              int, False, 0), 
                MetadataEntry(6, 'insertStopPosition', 
                              _('stop position of the insert fragment'), 
                              int, False, None), 
                MetadataEntry(7, 'associatedFeatures', 
                              _('extract associated features as '
                                'region annotations'), 
                              bool, False, True), 
                MetadataEntry(8, 'note', 
                              _('text note for the part'), str, False, ''), 
                MetadataEntry(9, 'referenceID', 
                              _('unique identifier referred by the part'), 
                              str, False, '')
            ]
        return entries

    def registerFileCombination(self, formatName: str, filenames: list[str], 
                                metadata: dict[int, object], sourceUploadID=None) \
                               -> SingleRegistrationResult:
        """
        Overrides FileRegistration.registerFileCombination()
        """
        result = SingleRegistrationResult(0)
        
        if not self.validMetadata(metadata, formatName):
            return result
        
        matchedMetadata = self.parseMetadata(metadata, formatName)
        if formatName in ('Genbank', 'Snapgene') and len(filenames) > 0:
            result = self.registerSequenceFile(filenames[0], formatName, 
                                               matchedMetadata, sourceUploadID=sourceUploadID)
        
        return result
    
    def registerSequenceFile(self, filename: str, fileFormat: str, 
                             metadata: dict[str, object], sourceUploadID=None) \
                            -> SingleRegistrationResult:
        """
        Register a genetic part from a sequence file.

        Parameters
        ----------
        filename : str
            The path to a sequence file containing the sequence and 
            annotations of a genetic part.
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
            result.message = _('missing part name')
            return result
        if metadata.get('functionality', '') not in \
           BasePartFactory.availableFunctionality():
            result.message = _('invalid part functionality')
            return result
        
        # Resolve the reference
        try:
            references = self.parseReferences(metadata.get('referenceID', ''))
        except Exception as e:
            result.message = _('invalid reference: {}').format(e)
            return result
        
        # Create a new part
        try:
            part = BasePartFactory.createFromSequenceFile(
                    filename, fileFormat.lower(), metadata['functionality'], 
                    metadata['name'], metadata['note'], 
                    metadata['qualifierKey'], metadata['startPosition'], 
                    metadata['insertStartPosition'],
                    metadata['insertStopPosition'], 
                    metadata['associatedFeatures'], references)
        except Exception as e:
            result.message = _('part creation failed: {}').format(e)
            return result
        
        if sourceUploadID is not None:
            for source in part.sequence.sourceFiles:
                source['uploadID'] = sourceUploadID
            for feature in part.sequence.features:
                feature['source']['uploadID'] = sourceUploadID

        # Deposit the genetic part into repository
        ID = self.repository.deposit(part)
        result.ID = ID
        
        result.setSuccessful()
        return result
