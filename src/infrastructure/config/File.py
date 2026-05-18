#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon May 18 10:30:16 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseFileConfig:
    """
    The base class of file parsing configuration.
    """
    def __init__(self, externalEncodings: list[str] = None):
        """
        Initialize a BaseFileConfig object.

        Parameters
        ----------
        textEncodings : list[str] or NoneType, optional
            A list of strings representing the possible encoding formats to  
            try when reading texts from external files, or None if the default 
            encoding shall be used.
            The default is None.

        Returns
        -------
        None.
        """
        if externalEncodings is not None:
            externalEncodings = externalEncodings.copy()
        self.externalEncodings = externalEncodings
