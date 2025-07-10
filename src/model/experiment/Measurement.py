#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:26:18 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure
from model.part.Part import BasePart


class BaseMeasurement:
    """
    The base class of experimental records.
    """
    def __init__(self, ID: str, part: BasePart, result: BaseMeasure, 
                 conditions: set[BaseMeasure] = None):        
        """
        Initialize a BaseMeasurement object.

        Parameters
        ----------
        ID : str
            The identity of the measurement.
        part : BasePart
            The genetic part associated with the measurement.
        result : BaseMeasure
            The measured value of a physical quantity.
        conditions : set[BaseMeasure], optional
            The experimental conditions under which the measurement was taken.
            The default is None, i.e. no known conditions.
        """
        self.ID = ID
        self.part = part
        self.result = result
        self.conditions: set[BaseMeasure] = conditions or set()
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseMeasurement
            A BaseMeasurement object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return self.part == other.part and \
               self.result == other.result and \
               self.conditions == other.condition
