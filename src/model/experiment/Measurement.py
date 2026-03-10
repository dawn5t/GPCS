#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:26:18 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from .Gene import BaseGene


class BaseMeasurement:
    """
    The base class of experimental records.
    """
    def __init__(self, ID: str, result: BaseMeasure, sampleID: str = '', 
                 gene: BaseGene = None, environment: BaseEnvironment = None):        
        """
        Initialize a BaseMeasurement object.

        Parameters
        ----------
        ID : str
            The identity of the measurement.
        result : BaseMeasure
            The measured value of a physical quantity.
        sampleID : str, optional
            The sample that was measured.
            The default is an empty string, i.e. no associated sample.
        gene : BaseGene or NoneType, optional
            The genetic materials associated with the measurement.
            The default is None, i.e. no associated genetic material.
        environment : BaseEnvironment or NoneType, optional
            The experimental conditions under which the measurement was taken.
            The default is None, i.e. no known conditions.
        """
        self.ID = ID
        self.gene = gene
        self.sampleID = sampleID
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
        return isinstance(other, self.__class__) and \
               self.gene == other.gene and \
               self.sampleID == other.sampleID and \
               self.result == other.result and \
               self.environment == other.environment
   
    def clone(self) -> 'BaseMeasurement':
        """
        Clone the object.

        Returns
        -------
        BaseMeasurement
            A new BaseMeasurement object.
        """
        return BaseMeasurement(self.ID, self.result.clone(), self.sampleID, 
                               self.gene.clone() if self.gene else None, 
                               self.environment.clone() if self.environment 
                               else None)
