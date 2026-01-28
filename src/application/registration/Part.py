#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 28 17:20:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from infrastructure.localization.Translation import BaseTranslation
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from model.part.PartException import PartNotFoundException
from model.part.PartFactory import BasePartFactory
from model.part.PartRepository import BasePartRepository
from .File import FileRegistration
from .Registration import BaseMetadataEntry
from .Result import BaseRegistrationResult


class PartsRegistrationResult(BaseRegistrationResult):
    """
    The container class for parts registration result.
    """
    def __init__(self, IDs: list[int], successful = False, message = ''):
        """
        Initialize a PartsRegistrationResult object.

        Parameters
        ----------
        ID : int
            An integer representing the identity of the registered part, 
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
        self.IDs = IDs

class PartRegistration:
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
        self.config = config or BaseServiceConfig()
        self.repository = \
            BasePartRepository(PartDB(self.config.staticResource))
    
    def registerSequences(self, functionality: str, names: list[str], 
                          sequences: list[str], startPositions: list[int]=None,
                          insertStartPositions: list[int] = None, 
                          insertStopPositions: list[int] = None, 
                          referenceIDs: list[str] = None) \
                         -> PartsRegistrationResult:
        """
        Register a list of genetic parts by their sequences.

        Parameters
        ----------
        functionality : str
            A string of either 'promoter', 'RBS' or 'terminator' indicating 
            the functionality of the parts to register.
        names : list[str]
            A list of strings representing the name of each parts.
        sequences : list[str]
            A list of strings representing the sequence of each parts.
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
        result = PartsRegistrationResult(0)
        if functionality not in BasePartFactory.availableFunctionality():
            result.message = 'invalid part functionliaty'
            return result
        
        # Create new genetic parts
        if startPositions is None:
            startPositions = [0] * len(sequences)
        if referenceIDs is None:
            referenceIDs = [None] * len(sequences)
        parts = [BasePartFactory.createFromSequence(functionality, name, 
                                                    sequence, start, 
                                                    insertStart, insertStop, 
                                                    [referenceID]) 
                 for name, sequence, start, 
                     insertStart, insertStop, referenceID in 
                     zip(names, sequences, startPositions, 
                         insertStartPositions, insertStopPositions, 
                         referenceIDs)]
        
        # Deposit the parts into repository
        result.IDs = [self.repository.deposit(X) for X in parts]
        
        result.setSuccessful()
        return result

class PartFileRegistration(FileRegistration):
    """
    The service class for registering genetic parts from files.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a PartFileRegistration object.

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
            BasePartRepository(PartDB(self.config.staticResource))
    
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
            return ['.gb']
        elif formatName == 'Snapgene':
            return ['.dna']
        else:
            return []
    
    def metadata(self, formatName: str) -> list[BaseMetadataEntry]:
        """
        Overrides FileRegistration.metadata()
        """
        _ = BaseTranslation(self.config.localizationOption).getTranslator()
        entries = [BaseMetadataEntry(1, 'name', _('part name'), str, True, '')]
        if formatName == 'Genbank' or formatName == 'Snapgene':
            entries += [
                BaseMetadataEntry(2, 'qualifierKey', 
                                  _('key of the qualifier specific '
                                    'to the part'), 
                                  str, False, 'label'), 
                BaseMetadataEntry(3, 'functionality', 
                                  _('functionality of the part'), 
                                  str, True, ''), 
                BaseMetadataEntry(4, 'startPosition', 
                                  _('start position of the part'), 
                                  int, False, 0), 
                BaseMetadataEntry(5, 'insertStartPosition', 
                                  _('start position of the insert fragment'), 
                                  int, False, 0), 
                BaseMetadataEntry(6, 'insertStopPosition', 
                                  _('stop position of the insert fragment'), 
                                  int, False, None), 
                BaseMetadataEntry(7, 'referenceID', 
                                  _('unique identifier referred by the part'), 
                                  str, False, '')
            ]
        return entries
    
    def registerFiles(self, formatName: str, filenames: list[str], 
                      metadata: dict[int, object]) -> PartsRegistrationResult:
        """
        Overrides FileRegistration.registerFiles()
        """
        result = PartsRegistrationResult(0)
        
        if not self.validMetadata(metadata, formatName):
            return result
        
        matchedMetadata = self.parseMetadata(metadata, formatName)
        if formatName in ('Genbank', 'Snapgene') and len(filenames) > 0:
            result = self.registerSequenceFile(filenames[0], formatName, 
                                               matchedMetadata)
        
        return result
    
    def registerSequenceFile(self, filename: str, fileFormat: str, 
                             metadata: dict[str, object]) \
                            -> PartsRegistrationResult:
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
        ExperimentFileRegistrationResult
            The result of registration.
        """
        result = PartsRegistrationResult(0)
        if metadata.get('name', '') == '':
            result.message = 'missing part name'
            return result
        if metadata.get('functionality', '') not in \
           BasePartFactory.availableFunctionality():
            result.message = 'invalid part functionality'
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
        
        # Create a new part
        part = BasePartFactory.createFromSequenceFile(
                filename, fileFormat.lower(), metadata['functionality'], 
                metadata['name'], metadata['qualifierKey'], 
                metadata['startPosition'], metadata['insertStartPosition'], 
                metadata['insertStopPosition'], references)
        
        # Deposit the genetic part into repository
        ID = self.repository.deposit(part)
        result.IDs = [ID]
        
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
