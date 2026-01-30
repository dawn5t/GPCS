#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 16:31:46 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import MethodDB
from infrastructure.localization.Translation import BaseTranslation
from model.method.MethodException import MethodNotFoundException
from model.method.MethodFactory import BaseMethodFactory
from model.method.MethodRepository import BaseMethodRepository
from .Registration import BaseMetadataEntry, BaseRegistration
from .Result import SingleRegistrationResult


class MethodRegistration(BaseRegistration):
    """
    The service class for registering experimental methods from files.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a MethodRegistration object.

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
            BaseMethodRepository(MethodDB(self.config.staticResource))
    
    def metadata(self, formatName: str = '') -> list[BaseMetadataEntry]:
        """
        Overrides BaseRegistration.metadata()
        """
        _ = BaseTranslation(self.config.localizationOption).getTranslator()
        entries = [BaseMetadataEntry(1, 'name', _('method name'), 
                                     str, True, ''), 
                   BaseMetadataEntry(2, 'date', _('date'), str, True, ''), 
                   BaseMetadataEntry(3, 'author', _('author'), str, True, '')]
        entries = sorted(entries, key = lambda X: X.ID)
        return entries
    
    def registerOperations(self, metadata: dict[str, object], 
                           stepNames: list[str], stepDescriptions: list[str]) \
                          -> SingleRegistrationResult:
        """
        Register an experimental method by its operating steps.

        Parameters
        ----------
        metadata : dict[str, object]
            A dict of key-value pairs representing IDs and values of 
            the required meta-information about the file.
        stepNames : list[str]
            A list of strings representing the short name for each step.
        stepDescriptions : list[str]
            A list of strings representing the detailed description for each 
            step. The length of the list equals to the length of **stepNames**.

        Returns
        -------
        SingleRegistrationResult
            The result of registration.
        """
        _ = BaseTranslation(self.config.localizationOption).getTranslator()
        
        result = SingleRegistrationResult(0)
        if not self.validMetadata(metadata, ''):
            return result
        
        metadata = self.parseMetadata(metadata, '')
        if metadata.get('name', '') == '':
            result.message = _('missing method name')
            return result
        
        # Create a new method
        try:
            method = \
                BaseMethodFactory.createFromOperatingSteps(stepNames, 
                                                           stepDescriptions)
        except Exception as e:
            result.message = _('method creation failed: {}').format(e)
            return result
        
        # Complete the rest meta-information for the method
        method.name = metadata['name']
        method.date = metadata['date']
        method.author = metadata['author']
        
        # Deposit the method into repository
        ID = self.repository.deposit(method)
        result.ID = ID
        
        result.setSuccessful()
        return result
    
    def remove(self, ID: int) -> bool:
        """
        Remove an experimental method of specified ID.

        Parameters
        ----------
        ID : int
            The identity of an experimental method to remove.

        Returns
        -------
        bool
            Whether the removal succeded.
        """
        try:
            self.repository.discard(ID)
        except MethodNotFoundException:
            return False
        return True
