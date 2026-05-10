#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 12:15:24 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.quantity.Measure import BaseMeasure


class BaseQueryResult:
    """
    The container class holding the query result.
    """
    def __init__(self, successful = False, message = ''):
        """
        Initialize a BaseQueryResult object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        
        Returns
        -------
        None.
        """
        self.successful = successful
        self.message = message
    
    def setItemNotFound(self, ID: int, itemType = 'Item'):
        """
        Append an error message about a required item not found.

        Parameters
        ----------
        speciesID : int
            The identity of a required item.
        item : str, optional
            The type of the required item.
            The default is 'Item'.

        Returns
        -------
        None.
        """
        self.message += '{} of ID {} not found'.format(itemType, ID)
    
    def setSuccessful(self, successful = True):
        """
        Set the state of the query result.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is True.

        Returns
        -------
        None.
        """
        self.successful = successful
    
    def setMessage(self, message: str):
        """
        Set the error message about the query result.

        Parameters
        ----------
        message : str
            A string containing additional information about the query.
            The default is an empty string.

        Returns
        -------
        None.
        """
        self.message = message

class Distribution:
    """
    The container class holding the probablistic distribution of 
    a physical quantity.
    """
    def __init__(self, values: list, densities: list):
        """
        Initialize a Distribution object.

        Parameters
        ----------
        values : list
            A list of object indicating the sample values taken from 
            the distribution.
        densities : list
            A list of numeric values representing the probability density for 
            each value in **values**. The length of the list equals to 
            the length  of **values**.

        Returns
        -------
        None.
        """
        self.values = values
        self.densities = densities

class Measure:
    """
    The container class holding the measured value of a physical quantity.
    """
    def __init__(self, name: str, value: object, unit: str = '', 
                 distribution: Distribution = None):
        """
        Initialize a BaseMeasure object.

        Parameters
        ----------
        name : str
            The name of the physical quantity.
        value : object
            The value of the corresponding physical quantity.
        unit : str, optional
            The unit of the corresponding physical quantity.
            The default is an empty string, i.e. no unit.
        distribution : Distribution or NoneType, optional
            The probablistic distribution of the numeric part of the physical 
            quantity, or None if no known distribution.
            The default is None.
        """
        self.name = name
        self.value = value
        self.unit = unit
        self.distribution = distribution
    
    @classmethod
    def fromModel(ClassType, measure: BaseMeasure) -> "Measure":
        """
        Construct a Measure object from a measure model.

        Parameters
        ----------
        measure : BaseMeasure
            A BaseMeasure object holding the information about a physical 
            quantity.

        Returns
        -------
        Measure
            A Measure object constructed from the given measure model.
        """
        if measure.value.distribution is None:
            distribution = None
        else:
            values = measure.value.distribution.values()
            densities = [measure.value.distribution(X) for X in values]
            distribution = Distribution(values, densities)
        return ClassType(measure.name, measure.value.value, str(measure.unit), 
                         distribution)

class Reference:
    """
    The container class holding the reference to an object.
    """
    def __init__(self, referenceType: str, ID: str, namespace: str = '', 
                 database: str = '', link: str = ''):
        """
        Initialize a Reference object.

        Parameters
        ----------
        referenceType : str
            A string of either 'link', 'DOI' or 'database' indicating the type 
            of the reference.
        ID : str
            The identity of the referred object within a namespace.
        namespace : str, optional
            The parent namespace of the referred object.
            The default is an empty string, i.e. the referred object is in 
            the same namespace as the referring object.
        database : str, optional
            The name of the database providing the reference, when 
            **referenceType** is 'database'.
            The default is an empty string, i.e. no database.
        link : str, optional
            The link (URL) associated with the reference. 
            The default is an empty string, i.e. no link.

        Returns
        -------
        None.
        """
        self.referenceType = referenceType
        self.ID = ID
        self.namespace = namespace
        self.database = database
        self.link = link
