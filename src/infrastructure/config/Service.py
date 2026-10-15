#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Jul 19 22:28:07 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import tempfile
from .Database import BaseDatabaseConfig
from .File import BaseFileConfig
from .Localization import BaseLocalizationConfig
from .Reference import BaseReferenceConfig


class BaseServiceConfig:
    """
    The base class of service configuration.
    """
    def __init__(self, staticResourcePath: str = '../db/static', 
                 temporaryResourcePath = '', subprocessCommandPrefix = '', 
                 locale: str = '', localePath: str = '../locale', 
                 databaseReferenceBaseUrlMap: dict[str, str] = None, 
                 externalTextEncodings: list[str] = None, 
                 debugOutput = False, originalResourcePath: str | None = None):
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
        locale : str, optional
            The locale to use for translation.
            The default is an empty string, i.e. use the default locale 
            specified by system.
        localePath : str, optional
            Path to the locale directory containing translations.
            The default is '../locale'.
        databaseReferenceBaseUrlMap : dict[str, str] or NoneType, optional
            A dictionary of [str, str] representing the name and the base URL 
            to external databases holding the references for entities managed 
            by the system, or None if no reference database.
            The default None.
        externalTextEncodings : list[str] or NoneType, optional
            A list of strings representing the possible encodings for parsing 
            external text files, or None if the default encoding shall be used.
            The default None.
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
        
        self.localizationOption = BaseLocalizationConfig(locale = locale, 
                                                         localeDir=localePath)
        
        self.referenceOption = BaseReferenceConfig(databaseReferenceBaseUrlMap)
        
        self.fileOption = BaseFileConfig(externalTextEncodings)
        
        self.originalResourcePath = originalResourcePath
        self.debugOutput = debugOutput
