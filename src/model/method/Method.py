#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jan 11 10:41:10 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Operation import BaseOperation


class BaseMethod:
    """
    The container class for experimental methods.
    """
    def __init__(self, ID: int, name: str, operation: BaseOperation, 
                 date: str = '', author: str = ''):
        """
        Initialize a BaseMethod object.

        Parameters
        ----------
        ID : int
            The identity of the method.
        name : str
            The name of the method.
        operations : BaseOperation
            A BaseOperation object representing the operating steps required 
            by the method.
        date : str, optional
            The date of establishment of the method.
            The default is an empty string.
        author : str, optional
            The author's name of the method. 
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.name = name
        self.date = date
        self.author = author
        self.operation = operation
