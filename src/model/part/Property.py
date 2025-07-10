#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 19:09:44 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure
from .Part import BasePart


class BaseProperty:
    """
    The base class of part properties.
    """
    def __init__(self, name: str, value: BaseMeasure):
        """
        Initialize a BaseFunctionality object.

        Parameters
        ----------
        name : str
            The name of the property.
        value : BaseMeasure
            The value of the property.

        Returns
        -------
        None.
        """
        self.name = name
        self.value = value

class RelativeProperty(BaseProperty):
    """
    The class for relative part properties.
    """
    def __init__(self, name: str, value: BaseMeasure, reference: BasePart):
        """
        Initialize a RelativeProperty object.

        Parameters
        ----------
        name : str
            The name of the functionality.
        value : BaseMeasure
            The value of the property.
        reference: BasePart
            The reference part used to derive the property value.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.reference = reference
