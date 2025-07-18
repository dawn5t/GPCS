#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 17:24:38 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure


class BaseEnvironment:
    """
    The base class of combinations of experimental conditions (environment).
    """
    def __init__(self, conditions: set[BaseMeasure] = None, 
                 name: str = ''):
        """
        Initialize a BaseEnvironment object.

        Parameters
        ----------
        conditions : set[BaseMeasure], optional
            The environmental conditions characterized by a set of physical 
            quantities.
            The default is None, i.e. no known conditions.
        name : str, optional
            The name of the environment. The default is an empty string.

        Returns
        -------
        None.
        """
        self.conditions = conditions or set()
        self.name = name
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseEnvironment
            A BaseEnvironment object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return self.conditions == other.conditions
    
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash(self.conditions)
