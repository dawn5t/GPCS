#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Aug  9 16:35:05 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseRegistrationResult:
    """
    The container class holding the registration result.
    """
    def __init__(self, successful = False, message = ''):
        """
        Initialize a BaseRegistrationResult object.

        Parameters
        ----------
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
        self.successful = successful
        self.message = message
    
    def setItemNotFound(self, ID: int, itemType = 'Item'):
        """
        Append an error message about a required item not found.

        Parameters
        ----------
        speciesID : int
            The identity of a required item.
        item : str, optional
            The type of the required item.
            The default is 'Item'.

        Returns
        -------
        None.
        """
        self.message += '{} of ID {} not found'.format(itemType, ID)
    
    def setSuccessful(self, successful = True):
        """
        Set the state of the registration result.

        Parameters
        ----------
        successful : bool, optional
            Whether the registration succeeded.
            The default is True.

        Returns
        -------
        None.
        """
        self.successful = successful
    
    def setMessage(self, message: str):
        """
        Set the error message about the registration result.

        Parameters
        ----------
        message : str
            A string containing additional information about the registration.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.message = message

class SingleRegistrationResult(BaseRegistrationResult):
    """
    The container class holding the registration result for a single item.
    """
    def __init__(self, ID: int, successful = False, message = ''):
        """
        Initialize a SingleRegistrationResult object.

        Parameters
        ----------
        ID : int
            An integer representing the identity of the registered item, 
            required when retrieving it from the database.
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
        super().__init__(successful, message)
        self.ID = ID

class MultipleRegistrationResult(BaseRegistrationResult):
    """
    The container class holding the registration result for multiple items.
    """
    def __init__(self, IDs: list[int], successful = False, message = ''):
        """
        Initialize a MultipleRegistrationResult object.

        Parameters
        ----------
        IDs : list[int]
            A list of integers representing the identity of each registered 
            item, required when retrieving them from the database.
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
        super().__init__(successful, message)
        self.IDs = IDs
