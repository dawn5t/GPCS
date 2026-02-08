#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 19 12:18:33 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Localization import BaseLocalizationConfig


class BaseTranslation:
    """
    The base class for translation services.
    """
    def __init__(self, 
                 config: BaseLocalizationConfig = BaseLocalizationConfig()):
        """
        Initialzie a BaseTranslation object.

        Parameters
        ----------
        config : BaseLocalizationConfig, optional
            A BaseLocalizationConfig object holding the configuration for 
            translating messages.
            The default is a BaseLocalizationConfig object initialized with 
            default arguments.

        Returns
        -------
        None.
        """
        self.config = config
    
    def getTranslator(self) -> object:
        """
        Get a translator associated with the specified locale.
        
        Returns
        -------
        object
            A callable object for translating a source message to a target 
            string of the specified locale.
        """
        return lambda X: X
    
    def translate(self, source: str) -> str:
        """
        Translate a source string to a target string of the specified locale.

        Parameters
        ----------
        message : str
            A source string to translate.

        Returns
        -------
        str
            The translated string.
        """
        return source
