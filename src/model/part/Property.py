#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 19:09:44 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure


class BaseProperty:
    """
    The base class of part properties.
    """
    def __init__(self, name: str, value: BaseMeasure, 
                 calibrationID: int = None):
        """
        Initialize a BaseFunctionality object.

        Parameters
        ----------
        name : str
            The name of the property.
        value : BaseMeasure
            The value of the property.
        calibrationID : int or None, optional
            An integer indicating the identity of the calibration performed  
            to obtain the property, or None if no associated calibration.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.value = value
        self.calibrationID = calibrationID
    
    def clone(self) -> 'BaseProperty':
        """
        Clone the object.

        Returns
        -------
        BaseProperty
            A new BaseProperty object.
        """
        return BaseProperty(self.name, self.value.clone(), self.calibrationID)

class RelativeProperty(BaseProperty):
    """
    The class for relative part properties.
    """
    def __init__(self, name: str, value: BaseMeasure, referenceID: int, 
                 calibrationID: int = None):
        """
        Initialize a RelativeProperty object.

        Parameters
        ----------
        name : str
            The name of the functionality.
        value : BaseMeasure
            The value of the property.
        reference: int
            The identity of a reference part used to derive the property value.
        calibrationID : int or None, optional
            An integer indicating the identity of the calibration performed  
            to obtain the property, or None if no associated calibration.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(name, value, calibrationID)
        self.referenceID = referenceID
    
    def clone(self) -> 'RelativeProperty':
        """
        Clone the object.

        Returns
        -------
        BaseProperty
            A new RelativeProperty object.
        """
        return RelativeProperty(self.name, self.value.clone(), 
                                self.referenceID, self.calibrationID)
