#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 10:50:08 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseOperatingStep:
    """
    The container class for operating steps in an experimental method.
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
    
    def __eq__(self, other: "BaseOperatingStep") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseOperatingStep
            A BaseOperatingStep object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.name == other.name and \
               self.description == other.description

class BaseOperation:
    """
    The container class for a collection of operating steps.
    """
    def __init__(self, steps: list[BaseOperatingStep]):
        """
        Initialize a BaseOperation object.

        Parameters
        ----------
        steps : list[BaseOperatingStep]
            A list of BaseOperatingStep included in the collection.

        Returns
        -------
        None.
        """
        self.steps = steps
    
    def __eq__(self, other: "BaseOperation") -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseOperation
            A BaseOperation object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.steps == other.steps
