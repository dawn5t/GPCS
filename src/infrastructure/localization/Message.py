#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Feb  7 12:31:34 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import gettext
from infrastructure.config.Localization import BaseLocalizationConfig
from .Translation import BaseTranslation


class MessageTranslation(BaseTranslation):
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
        super().__init__(config)
        try:
            self.translation = gettext.translation('GPCS', config.localeDir, 
                                                   [config.locale])
        except FileNotFoundError:
            self.translation = None
    
    def getTranslator(self) -> object:
        """
        Overrides BaseTranslation.getTranslator().
        """
        if self.translation:
            return self.translation.gettext
        return lambda X: X
    
    def translate(self, source: str) -> str:
        """
        Overrides BaseTranslation.translate().
        """
        if self.translation:
            return self.translation.gettext(source)
        return source
