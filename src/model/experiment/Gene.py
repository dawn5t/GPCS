#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Sep 15 12:03:18 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseGene:
    """
    The base class for genetic materials used in experiements.
    """
    def __init__(self, contextID: int, partIDs: set[int]):
        """
        Initialize a BaseGene object.

        Parameters
        ----------
        contextID : int
            The identity of a genetic context in which genetic parts were 
            characterized in a measurement.
        partIDs : set[int]
            The identity of a collection of genetic parts characterized 
            in a measurement.

        Returns
        -------
        None.
        """
        self.contextID = contextID
        self.partIDs = partIDs
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseGene
            A BaseGene object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.contextID == other.contextID and \
               self.partIDs == other.partIDs
    
    def __hash__(self) -> int:
        """
        Determine the hash value for the object.

        Returns
        -------
        int
            The hash value for the current state of the object.
        """
        return hash((self.contextID, tuple(sorted(self.partIDs))))
    
    def clone(self) -> 'BaseGene':
        """
        Clone the object.

        Returns
        -------
        BaseGene
            A new BaseGene object.
        """
        return BaseGene(self.contextID, self.partIDs.copy())
