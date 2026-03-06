#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  2 16:38:36 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseCommandResult:
    """
    The container class holding the command result.
    """
    def __init__(self, successful = False, message = ''):
        """
        Initialize a BaseCommandResult object.

        Parameters
        ----------
        successful : bool, optional
            Whether the command succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the command.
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
        Set the state of the command result.

        Parameters
        ----------
        successful : bool, optional
            Whether the command succeeded.
            The default is True.

        Returns
        -------
        None.
        """
        self.successful = successful
    
    def setMessage(self, message: str):
        """
        Set the error message about the command result.

        Parameters
        ----------
        message : str
            A string containing additional information about the command.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.message = message
