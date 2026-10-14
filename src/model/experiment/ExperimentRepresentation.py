#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Oct 30 19:08:28 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

class ExperimentsPreview:
    """
    The container class holding the meta-information of multiple experiments.
    """
    def __init__(self, IDs: list[int], names: list[str], dates: list[str], 
                 authors: list[str], recordCounts: list[int], totalCount: int = None):
        """
        Initialize a ExperimentsPreview object.

        Parameters
        ----------
        IDs : list[int]
            A list of integers representing the identity of each experiment.
        names : list[str]
            A list of strings representing the name of each experimental 
            dataset.
            The length of the list equals to the length of **IDs**.
        dates : list[str]
            A list of strings representing the beginning date of each 
            experimental 
            dataset.
            The length of the list equals to the length of **IDs**.
        authors : list[str]
            A list of strings representing the author of each experimental 
            dataset.
            The length of the list equals to the length of **IDs**.
        recordCounts : list[int]
            A list of integers representing the number of records in each 
            experimental dataset.
            The length of the list equals to the length of **IDs**.

        Returns
        -------
        None.
        """
        self.IDs = IDs
        self.names = names
        self.dates = dates
        self.authors = authors
        self.recordCounts = recordCounts
        self.totalCount = totalCount
