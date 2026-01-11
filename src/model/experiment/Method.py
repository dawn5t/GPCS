#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jan 11 10:41:10 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseOperation:
    """
    The container class for operational steps in an experimental method.
    """
    def __init__(self, name: str, description: str):
        """
        Initialize a BaseOperation object.

        Parameters
        ----------
        name : str
            The name (short title) for the operation.
        description : str
            The full text describing the operation.

        Returns
        -------
        None.
        """
        self.name = name
        self.description = description

class BaseMethod:
    """
    The container class for experimental methods.
    """
    def __init__(self, name: str, operations: list[BaseOperation] = None, 
                 date: str = '', author: str = ''):
        """
        Initialize a BaseMethod object.

        Parameters
        ----------
        name : str
            The name of the method.
        operations : list[BaseOperation] or NoneType, optional
            A list of BaseOperation object representing the operational steps 
            required by the method, or None if no known steps.
            The default is None.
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
        self.name = name
        self.date = date
        self.author = author
        self.operations = operations or list()
