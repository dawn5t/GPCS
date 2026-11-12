#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Oct 30 18:26:26 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Part import BasePart


class PartsPreview:
    """
    The container class holding the meta-information of multiple parts.
    """
    def __init__(self, IDs: list[int], names: list[str], 
                 functionalities: list[str], sequences: list[str], parts: list[BasePart] | None = None,
                 totalCount: int = 0):
        """
        Initialize a PartsPreview object.

        Parameters
        ----------
        IDs : list[int]
            A list of integers representing the identity of each part.
        names : list[str]
            A list of strings representing the name of each part.
            The length of the list equals to the length of **IDs**.
        functionalities : list[str]
            A list of strings representing the functionality of each part.
            The length of the list equals to the length of **IDs**.
        sequences : list[str]
            A list of strings representing the sequence of each part.
            The length of the list equals to the length of **IDs**.

        Returns
        -------
        None.
        """
        self.IDs = IDs
        self.names = names
        self.functionalities = functionalities
        self.sequences = sequences
        # Reuse only the selected page entities, without a second repository read.
        self.parts = parts or []
        self.totalCount = totalCount
