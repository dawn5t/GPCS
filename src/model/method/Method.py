#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jan 11 10:41:10 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.versioning.Datetime import Date
from .Operation import BaseOperation


class BaseMethod:
    """
    The container class for experimental methods.
    """
    def __init__(self, ID: int, name: str, operation: BaseOperation, 
                 date: Date = None, author: str = '', 
                 references: ReferenceList = None):
        """
        Initialize a BaseMethod object.

        Parameters
        ----------
        ID : int
            The identity of the method.
        name : str
            The name of the method.
        operation : BaseOperation
            A BaseOperation object representing the operating steps required 
            by the method.
        date : Date or NoneType, optional
            The date of establishment of the method, or NoneType if no known 
            date.
            The default is None.
        author : str, optional
            The author's name of the method. 
            The default is an empty string.
        references : ReferenceList or NoneType, optional
            A list of references to the method, or None if no known reference.
            The default is None.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.name = name
        self.date = date or Date()
        self.author = author
        self.operation = operation
        self.references = references or ReferenceList()
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseMethod
            A BaseMethod object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.name == other.name and \
               self.date == other.date and \
               self.author == other.author and \
               self.operation == other.operation and \
               self.references == other.references
