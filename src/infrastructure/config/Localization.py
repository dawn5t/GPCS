#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 19 12:04:22 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from locale import getdefaultlocale


class BaseLocalizationConfig:
    """
    The base class of localization (l10n) configuration.
    """
    def __init__(self, locale: str = '', localeDir = '../locale'):
        """
        Initialize a LocalizationConfig object.

        Parameters
        ----------
        locale : str, optional
            The desired locale for translating messages.
            The default is an empty string, i.e. use the default locale 
            specified by system.

        Returns
        -------
        None.
        """
        self.locale = locale
        if len(self.locale) == 0:
            self.locale = getdefaultlocale()[0]
        self.localeDir = localeDir
