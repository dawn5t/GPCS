#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Jul 19 22:28:07 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Database import BaseDatabaseConfig


class BaseServiceConfig:
    """
    The base class of service configuration.
    """
    def __init__(self, staticResourcePath = '../db/static'):
        """
        Initialize a BaseServiceConfig object.

        Parameters
        ----------
        staticResourcePath : str, optional
            Path to the root directory containing static resources. 
            The default is '../db/static'.

        Returns
        -------
        None.
        """
        self.staticResource = BaseDatabaseConfig(staticResourcePath)
