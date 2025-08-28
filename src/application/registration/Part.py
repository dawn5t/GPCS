#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Aug 28 17:20:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from model.part.PartFactory import BasePartFactory
from model.part.PartRepository import BasePartRepository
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
        self.partDB = PartDB(self.config.staticResource)
    
    def registerSequences(self, functionality: str, names: list[str], 
                          sequences: list[str], startPositions: list[int]=None,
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
        if functionality not in ('promoter', 'RBS', 'terminator'):
            result.message = 'invalid part functionliaty'
            return result
        
        # Create new genetic parts
        if startPositions is None:
            startPositions = [0] * len(sequences)
        if referenceIDs is None:
            referenceIDs = [''] * len(sequences)
        parts = [BasePartFactory.createFromSequence(functionality, name, 
                                                    sequence, start, 
                                                    referenceID)
                 for name, sequence, start, referenceID in 
                     zip(names, sequences, startPositions, referenceIDs)]
        
        # Deposit the parts into repository
        repository = BasePartRepository(self.partDB)
        result.IDs = [repository.deposit(X) for X in parts]
        
        result.setSuccessful()
        return result
