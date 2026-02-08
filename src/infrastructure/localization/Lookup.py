#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Feb  7 12:25:14 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Localization import BaseLocalizationConfig
from .Translation import BaseTranslation


LookupTable = dict[str, str]

class LookupTranslation(BaseTranslation):
    """
    The class for translation based on lookup tables.
    """
    def __init__(self, localeMap: dict[str, LookupTable], 
                 config: BaseLocalizationConfig = BaseLocalizationConfig()):
        """
        Initialzie a LookupTranslation object.

        Parameters
        ----------
        localeMap: dict[str, LookupTable]
            A dictionary of strings pointing to LookupTable objects 
            representing the available locales and the corresponding 
            dictionaries for translation.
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
        self.localeMap = localeMap
    
    @staticmethod
    def matchLocale(query: str, locales: list[str]) -> str:
        """
        Match a locale in a list of locale names.

        Parameters
        ----------
        query : str
            A string representing the locale to search.
        locales : list[str]
            A list of strings representing the locale names to match.

        Returns
        -------
        str
            A string representing an item in **locales** that best matches 
            **query**, or an empty string if no match can be found.
        """
        matched = next(iter(X for X in locales if X == query), None)
        if matched is None:
            matched = next(iter(X for X in locales if query.startswith(X)), '')
        return matched
    
    def getTranslator(self) -> object:
        """
        Overrides BaseTranslation.getTranslator().
        """
        locale = self.matchLocale(self.config.locale, self.localeMap.keys())
        translation = self.localeMap.get(locale, None)
        if translation is not None:
            return lambda X: translation.get(X, X)
        return lambda X: X
    
    def translate(self, source: str) -> str:
        """
        Overrides BaseTranslation.translate().
        """
        locale = self.matchLocale(self.config.locale, self.localeMap.keys())
        translation = self.localeMap.get(locale, None)
        if translation is not None:
            return translation.get(source, source)
        return source
