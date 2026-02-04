#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Feb  4 10:47:27 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class CalibrationsPreview:
    """
    The container class holding the meta-information of multiple calibrations.
    """
    def __init__(self, IDs: list[int], names: list[str], dates: list[str], 
                 authors: list[str], partIDs: list[list[int]]):
        """
        Initialize a CalibrationsPreview object.

        Parameters
        ----------
        IDs : list[int]
            A list of integers representing the identity of each calibration.
        names : list[str]
            A list of strings representing the name of each calibration.
            The length of the list equals to the length of **IDs**.
        dates : list[str]
            A list of strings representing the beginning date of each 
            calibration.
            The length of the list equals to the length of **IDs**.
        authors : list[str]
            A list of strings representing the author of each calibration.
            The length of the list equals to the length of **IDs**.
        partIDs: list[list[int]]
            A list of lists of integers representing the identity of genetic 
            parts calibrated in each calibration.
            The length of the outer list equals to the length of **IDs**, and 
            the length of each inner list equals to the number of parts 
            calibrated in the corresponding calibration.

        Returns
        -------
        None.
        """
        self.IDs = IDs
        self.names = names
        self.dates = dates
        self.authors = authors
        self.partIDs = partIDs
