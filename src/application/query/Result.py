#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 12:15:24 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseQueryResult:
    """
    The container class holding the query result.
    """
    def __init__(self, successful = False, message = ''):
        """
        Initialize a BaseQueryResult object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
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
        Set the state of the query result.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is True.

        Returns
        -------
        None.
        """
        self.successful = successful
    
    def setMessage(self, message: str):
        """
        Set the error message about the query result.

        Parameters
        ----------
        message : str
            A string containing additional information about the query.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.message = message
