#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 12:14:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from infrastructure.reference.Reference import LinkReference
from model.part.PartRepository import BasePartRepository
from .Result import BaseQueryResult, Reference


class PartsView(BaseQueryResult):
    """
    The class holding the view of genetic parts.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 IDs: list[int] = None, names: list[str] = None, 
                 functionalities: list[str] = None, 
                 sequences: list[str] = None):
        """
        Initialize a PartView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        IDs : list[int] or NoneType, optional
            A list of integers representing the identity of each part.
            The default is None, i.e. no matched part in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        functionalities : list[str] or NoneType, optional
            A list of strings representing the functionality of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        sequences : list[str] or NoneType, optional
            A list of strings representing the sequence of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.IDs = IDs
        self.names = names
        self.functionalities = functionalities
        self.sequences = sequences

class PartView(BaseQueryResult):
    """
    The class holding the view of a single genetic part.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', functionality: str = '', 
                 sequence: str = '', references: list[Reference] = None):
        """
        Initialize a PartView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the part.
            The default is 0.
        name : str, optional
            A string representing the name of the part. 
            The default is an empty string.
        functionality : str, optional
            A string representing the functionality of the part. 
            The default is an empty string.
        sequence : str, optional
            A string representing the sequence of the part.
            The default is an empty string.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the part, 
            or None if no associated references.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID
        self.name = name
        self.functionality = functionality
        self.sequence = sequence
        self.references = references

class PartQuery:
    """
    The service class for querying genetic parts.
    """
    def __init__(self, config: BaseServiceConfig = None):
        """
        Initialize a PartQuery object.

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
        database = PartDB(self.config.staticResource)
        self.repository = BasePartRepository(database)
    
    def exists(self, ID: int) -> bool:
        """
        Determine if a part of specified ID exists in the repository

        Parameters
        ----------
        ID : int
            Identity of a part.

        Returns
        -------
        bool
            True if the specified part exists, False otherwise.
        """
        return self.repository.exists(ID)
    
    def view(self) -> PartsView:
        """
        View the parts in the database.

        Returns
        -------
        PartView
            A PartView representing a view of the specified parts.
        """
        parts = self.repository.retrieveAll()
        return PartsView(True, IDs = [X.ID for X in parts], 
                         names = [X.name for X in parts], 
                         functionalities = 
                         [X.functionality.name for X in parts], 
                         sequences = [str(X.sequence) for X in parts])
    
    def viewDetail(self, ID: int) -> PartView:
        """
        View a part in the database.

        Returns
        -------
        PartView
            A PartView representing a view of the specified part.
        """
        part = self.repository.retrieveByID(ID)
        references = [Reference(X.ID, X.getNamespace(), 
                                X.getURL() if isinstance(X, LinkReference)
                                else '') 
                      for X in part.references]
        return PartView(True, ID = ID, name = part.name, 
                        functionality = part.functionality.name, 
                        sequence = str(part.sequence), 
                        references = references)
