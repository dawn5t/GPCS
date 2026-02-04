#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 22:21:27 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os
from infrastructure.config.Database import BaseDatabaseConfig


class BaseStaticResource:
    """
    The base class of database of static resource
    """
    def __init__(self, config = BaseDatabaseConfig(), name = ''):
        """
        Initialize a BaseStaticResource object
        
        Parameters
        ----------
        config : BaseDatabaseConfig, optional
            An object of BaseDatabaseConfig class or its sub-class, 
            containing database configuration.

        Returns
        -------
        None.
        """
        self.config = config
        self.path = os.path.join(self.config.staticPath, name)
        if not os.path.exists(self.path):
            os.mkdir(self.path)
    
    def dataDirectory(self, ID: int) -> str:
        """
        Get the base directory of an entity

        Parameters
        ----------
        ID : int
            The identify of the target entity.

        Returns
        -------
        str
            The path to the target entity.
        """
        if ID > 0:
            return os.path.join(self.path, str(ID))
        else:
            return ''
    
    def count(self) -> int:
        """
        Count all entities.

        Returns
        -------
        int
            Total number of entities in the database.
        """
        return len(os.listdir(self.path))
        
    def idList(self) -> list[int]:
        """
        Get a list of IDs of all entities

        Returns
        -------
        list[int]
            A list of integers representing IDs of all entities.
        """
        return sorted(int(X) for X in os.listdir(self.path) if X.isdigit())
    
    def exists(self, ID: int) -> bool:
        """
        Determine if an entity of given ID already exists in the database

        Parameters
        ----------
        ID : int
            The ID of the entity to search.

        Returns
        -------
        bool
            Whether the specified entity exists.
        """
        return ID in self.idList()
    
    def getAvailableIntID(self) -> int:
        """
        Get an integer that has not been used as an object's identity

        Returns
        -------
        int
            An integer identity that can be assigned to a new object.
        """
        intIdList = [X if type(X) == int else int(X) if X.isdigit() else 0 
                     for X in self.idList()]
        if len(intIdList) > 0:
            return max(intIdList) + 1
        else:
            return 1

class CalibrationDB(BaseStaticResource):
    """
    The class of database for calibrations of genetic parts
    """
    def __init__(self, config = BaseDatabaseConfig()):
        super().__init__(config, 'calibration')

class ContextDB(BaseStaticResource):
    """
    The class of database for genetic contexts
    """
    def __init__(self, config = BaseDatabaseConfig()):
        super().__init__(config, 'context')

class ExperimentDB(BaseStaticResource):
    """
    The class of database for experiment datasets
    """
    def __init__(self, config = BaseDatabaseConfig()):
        super().__init__(config, 'experiment')

class MethodDB(BaseStaticResource):
    """
    The class of database for experimental methods
    """
    def __init__(self, config = BaseDatabaseConfig()):
        super().__init__(config, 'method')

class PartDB(BaseStaticResource):
    """
    The class of database for genetic parts
    """
    def __init__(self, config = BaseDatabaseConfig()):
        super().__init__(config, 'part')

class ReferenceDB(BaseStaticResource):
    """
    The class of database for references
    """
    def __init__(self, config = BaseDatabaseConfig()):
        super().__init__(config, 'reference')
