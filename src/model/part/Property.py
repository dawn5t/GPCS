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
    
    def clone(self) -> 'BaseProperty':
        """
        Clone the object.

        Returns
        -------
        BaseProperty
            A new BaseProperty object.
        """
        return BaseProperty(self.name, self.value.clone())

class RelativeProperty(BaseProperty):
    """
    The class for relative part properties.
    """
    def __init__(self, name: str, value: BaseMeasure, referenceID: int):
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

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.referenceID = referenceID
    
    def clone(self) -> 'RelativeProperty':
        """
        Clone the object.

        Returns
        -------
        RelativeProperty
            A new RelativeProperty object.
        """
        return RelativeProperty(self.name,self.value.clone(),self.referenceID)
