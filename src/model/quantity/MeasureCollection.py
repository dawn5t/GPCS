#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri May  1 19:25:31 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import json
from .Measure import BaseMeasure


class MeasureList:
    """
    The container class for BaseMeasure classes.
    """
    def __init__(self, measures: list[BaseMeasure] = None):
        """
        Initialize a MeasureList object.

        Parameters
        ----------
        measure : list[BaseMeasure] or NoneType, optional
            A list of BaseMeasure objects to include in the collection, or 
            None if no measure to include.
            The default is None.

        Returns
        -------
        None.
        """
        if measures is not None:
            self.measures = sorted(set(measures), 
                                   key = lambda X: measures.index(X))
        else:
            self.measures = []
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : MeasureList
            A MeasureList object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               len(self.measures) == len(other.measures) and \
               all(X in self.measures for X in other.measures)
    
    def __getitem__(self, index: int) -> BaseMeasure:
        """
        Get a measure by its index.

        Parameters
        ----------
        index : int
            The index of a measure.

        Returns
        -------
        BaseMeasure
            The corresponding measure.
        """
        return self.measures[index]
    
    def __iter__(self) -> object:
        """
        Get an iterator for the measures in the list.
        
        Returns
        -------
        object
            An iterator for the measures.
        """
        return iter(self.measures)
    
    def __len__(self) -> int:
        """
        Get the number of measures in the list.

        Returns
        -------
        int
            The total number of measures.
        """
        return len(self.measures)
    
    @classmethod
    def fromJSON(ClassType, classData: str):
        """
        Deserialize a JSON string to a MeasureList object.

        Returns
        -------
        MeasureList
            A MeasureList object constructed from the given JSON string.
        """
        return ClassType(ClassType.readSourceMeasures(classData))

    @staticmethod
    def readSourceMeasures(classData: str) -> list[BaseMeasure]:
        """Read physical entries before MeasureList deduplicates their contents."""
        return [BaseMeasure.fromDict(value) for value in json.loads(classData)]
    
    def toJSON(self) -> dict:
        """
        Serialize the object to a JSON string.

        Returns
        -------
        str
            A JSON string containing the class data.
        """
        return json.dumps([X.toDict() for X in self.measures])
    
    def index(self, measure: BaseMeasure) -> int:
        """
        Get the index of a measure in the collection.

        Parameters
        ----------
        measure : BaseMeasure
            A BaseMeasure object to search in the collection.

        Returns
        -------
        int
            An integer representing the index of the specified measure.
        """
        return self.measures.index(measure)
