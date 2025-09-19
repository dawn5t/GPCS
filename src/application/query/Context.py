#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 19:41:37 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ContextDB
from model.context.ContextRepository import BaseContextRepository
from .Result import BaseQueryResult


class ContextsView(BaseQueryResult):
    """
    The class holding the view of genetic contexts.
    """
    def __init__(self, successful = False, message = '', IDs: list[int] = None,
                 names: list[str] = None, types: list[str] = None, 
                 hosts: list[str] = None):
        """
        Initialize a ContextView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        IDs : list[int] or NoneType, optional
            A list of integers representing the identity of each context.
            The default is None, i.e. no matched context in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each context. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        types : list[str] or NoneType, optional
            A list of strings representing the type of each context. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        hosts : list[str] or NoneType, optional
            A list of strings representing the host species of each context. 
            The length of the list equals to the length of **IDs**.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.IDs = IDs
        self.names = names
        self.types = types
        self.hosts = hosts

class ContextQuery:
    """
    The service class for querying genetic contexts.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a ContextQuery object.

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
        database = ContextDB(self.config.staticResource)
        self.repository = BaseContextRepository(database)
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a context of specified ID exists in the repository

        Parameters
        ----------
        ID : int
            Identity of a context.

        Returns
        -------
        bool
            True if the specified context exists, False otherwise.
        """
        return self.repository.exists(ID)
    
    def view(self) -> ContextsView:
        """
        View the contexts in the database.

        Returns
        -------
        ContextView
            A ContextView representing a view of the specified contexts.
        """
        contexts = self.repository.retrieveAll()
        return ContextsView(True, IDs = [X.ID for X in contexts], 
                            names = [X.name for X in contexts], 
                            types = [X.contextType for X in contexts], 
                            hosts = [X.host for X in contexts])
