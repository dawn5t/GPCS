#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:26:18 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure


class BaseMeasurement:
    """
    The base class of experimental records.
    """
    def __init__(self, ID: str, result: BaseMeasure, partID: int = None, 
                 environment: BaseEnvironment = None):        
        """
        Initialize a BaseMeasurement object.

        Parameters
        ----------
        ID : str
            The identity of the measurement.
        result : BaseMeasure
            The measured value of a physical quantity.
        partID : int, optional
            The identity of a genetic part associated with the measurement.
            The default is None, i.e. no associated genetic part.
        environment : BaseEnvironment, optional
            The experimental conditions under which the measurement was taken.
            The default is None, i.e. no known conditions.
        """
        self.ID = ID
        self.partID = partID
        self.result = result
        self.environment = environment or BaseEnvironment()
    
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
        return isinstance(other, BaseMeasurement) and \
               self.partID == other.partID and \
               self.result == other.result and \
               self.environment == other.environment
