#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 19 12:18:33 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import gettext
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
        try:
            self.translation = gettext.translation('GPCS', config.localeDir, 
                                                   [config.locale])
        except FileNotFoundError:
            self.translation = None
    
    def getTranslator(self) -> object:
        """
        Get a translator associated with the specified locale.
        
        Returns
        -------
        object
            A callable object for translating a source message to a target 
            string of the specified locale.
        """
        if self.translation:
            return self.translation.gettext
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
        if self.translation:
            return self.translation.gettext(source)
        return source
