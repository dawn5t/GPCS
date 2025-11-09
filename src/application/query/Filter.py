#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov  8 11:39:08 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class QueryFilter:
    """
    The container class holding the criteria for filtering entries in database.
    """
    def __init__(self, name: str, operator = '=', value = None):
        """
        Initialize a QueryFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        operator : str, optional
            The operator to apply to the value, either '=', '<', '>', 
            '<=' or '>='.
            The default is '=', i.e. 'equals to'.
        value : object, optional
            The value to be used for binary operators. 
            The default is None.

        Returns
        -------
        None.

        """
        self.name = name
        self.operator = operator
        self.value = value
    
    def __str__(self) -> str:
        """
        Get a string representation of the filter.

        Returns
        -------
        str
            A string representing the filtering criteria.
        """
        if self.value is not None:
            if type(self.value) in (int, float):
                return '{}{}{}'.format(self.name, self.operator, self.value)
            return '{}{}"{}"'.format(self.name, self.operator, self.value)
        return '{}({})'.format(self.operator, self.name)
