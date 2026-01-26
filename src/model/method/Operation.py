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
