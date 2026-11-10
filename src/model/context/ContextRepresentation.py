#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Oct 30 19:01:18 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

class ContextsPreview:
    """
    The container class holding the meta-information of multiple contexts.
    """
    def __init__(self, IDs: list[int], names: list[str], types: list[str], 
                 hosts: list[str], totalCount: int = None):
        """
        Initialize a ContextsPreview object.

        Parameters
        ----------
        IDs : list[int]
            A list of integers representing the identity of each context.
        names : list[str]
            A list of strings representing the name of each context.
            The length of the list equals to the length of **IDs**.
        types : list[str]
            A list of strings representing the type of each context.
            The length of the list equals to the length of **IDs**.
        hosts : list[str]
            A list of strings representing the host of each context.
            The length of the list equals to the length of **IDs**.

        Returns
        -------
        None.
        """
        self.IDs = IDs
        self.names = names
        self.types = types
        self.hosts = hosts
        self.totalCount = totalCount
