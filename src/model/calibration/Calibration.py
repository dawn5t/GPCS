#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Feb  4 10:23:23 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseCalibration:
    """
    The base container class for calibration records of genetic parts.
    """
    def __init__(self, ID: int, partIDs: list[int], 
                 contextIDs: list[int] = None, 
                 experimentIDs: list[int] = None, name: str = '', 
                 date: str = '', author: str = '', calibrationType: str = ''):
        """
        Initialize a BaseCalibration object.

        Parameters
        ----------
        ID : int
            The identity of the calibration.
        partIDs : list[int]
            A list of integers representing the identity of the genetic parts 
            have been calibrated.
        contextIDs : list[int] or NoneType, optional
            A list of integers representing the identity of the genetic 
            contexts in which the genetic parts have been calibrated.
        experimentIDs : list[int] or NoneType, optional
            A list of integers representing the identity of the experimental  
            datasets based on which the genetic parts have been calibrated.
        name : str, optional
            The name of the calibration. The default is an empty string.
        date : str, optional
            The date of the calibration. The default is an empty string.
        author : str, optional
            The author's name of the calibration. 
            The default is an empty string.
        calibrationType : str, optional
            The type of the calibration. The default is an empty string.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.partIDs = partIDs
        self.contextIDs = contextIDs or list()
        self.experimentIDs = experimentIDs or list()
        self.name = name
        self.date = date
        self.author = author
        self.calibrationType = calibrationType
