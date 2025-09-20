#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Jul 19 22:28:07 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import tempfile
from .Database import BaseDatabaseConfig


class BaseServiceConfig:
    """
    The base class of service configuration.
    """
    def __init__(self, staticResourcePath = '../db/static', 
                 temporaryResourcePath = '', subprocessCommandPrefix = '', 
                 debugOutput = False):
        """
        Initialize a BaseServiceConfig object.

        Parameters
        ----------
        staticResourcePath : str, optional
            Path to the root directory containing static resources. 
            The default is '../db/static'.
        temporaryResourcePath : str, optional
            Path to the directory to store temporary resources.
            The default is an empty string, i.e. using the default temporary 
            directory specified by system.
        subprocessCommandPrefix : str, optional
            The prefix of the path to all executables invoked as subprocesses.
            The default is an empty string, i.e. using the default path for 
            specified by system.
        debugOutput : bool, optional
            Whether to print debug information to the standard output.
            The default is False.

        Returns
        -------
        None.
        """
        self.staticResource = BaseDatabaseConfig(staticResourcePath)
        
        if len(temporaryResourcePath) == 0:
            temporaryResourcePath = tempfile.gettempdir()
        self.temporaryResource = BaseDatabaseConfig(temporaryResourcePath)
        
        self.debugOutput = debugOutput
