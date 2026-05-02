#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri May  1 20:24:32 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Environment import BaseEnvironment


class EnvironmentList:
    """
    The container class for BaseEnvironment classes.
    """
    def __init__(self, environments: list[BaseEnvironment] = None):
        """
        Initialize an EnvironmentList object.

        Parameters
        ----------
        environment : list[BaseEnvironment] or NoneType, optional
            A list of BaseEnvironment objects to include in the collection, or 
            None if no environment to include.
            The default is None.

        Returns
        -------
        None.
        """
        if environments is not None:
            self.environments = sorted(set(environments), 
                                       key = lambda X: environments.index(X))
        else:
            self.environments = []
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : EnvironmentList
            An EnvironmentList object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               len(self.environments) == len(other.environments) and \
               all(X in self.environments for X in other.environments)
    
    def __getitem__(self, index: int) -> BaseEnvironment:
        """
        Get an environment by its index.

        Parameters
        ----------
        index : int
            The index of an environment.

        Returns
        -------
        BaseEnvironment
            The corresponding environment.
        """
        return self.environments[index]
    
    def __iter__(self) -> object:
        """
        Get an iterator for the environments in the list.
        
        Returns
        -------
        object
            An iterator for the environments.
        """
        return iter(self.environments)
    
    def __len__(self) -> int:
        """
        Get the number of environments in the list.

        Returns
        -------
        int
            The total number of environments.
        """
        return len(self.environments)
    
    def index(self, environment: BaseEnvironment) -> int:
        """
        Get the index of an environment in the collection.

        Parameters
        ----------
        environment : BaseEnvironment
            A BaseEnvironment object to search in the collection.

        Returns
        -------
        int
            An integer representing the index of the specified environment.
        """
        return self.environments.index(environment)
