#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Oct 18 18:19:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Reference import BaseReference, LinkReference, DOIReferenece


class BaseReferenceFactory:
    """
    The factory class for BaseReference.
    """
    @staticmethod
    def availableType() -> list[str]:
        """
        Get the supported types of reference.

        Returns
        -------
        list[str]
            A list of string representing the supported reference types.
        """
        return ('', 'link', 'DOI')
        
    @staticmethod
    def createFromDict(classData: dict) -> BaseReference:
        """
        Create a BaseReference object from a dictionary.

        Parameters
        ----------
        classData : dict
            A dictionary containing the information about a reference.

        Returns
        -------
        BaseReference
            A new BaseReference object.
        """
        if 'referenceType' in classData:
            if classData['referenceType'] == 'link':
                return LinkReference.fromDict(classData)
            if classData['referenceType'] == 'DOI':
                return DOIReferenece.fromDict(classData)
        return BaseReference.fromDict(classData)
