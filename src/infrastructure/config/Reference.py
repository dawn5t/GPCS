#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Nov 19 17:10:16 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseReferenceConfig:
    """
    The base class of reference configuration.
    """
    def __init__(self, baseUrlMap: dict[str, str] = None):
        """
        Initialize a BaseReferenceConfig object.

        Parameters
        ----------
        baseUrlMap : dict or NoneType, optional
            A dictionary of [str, str] representing the reference types and 
            their corresponding base URLs, or None if the default base URLs 
            shall be used.
            The default is None.

        Returns
        -------
        None.
        """
        self.baseUrlMap = baseUrlMap or dict()
