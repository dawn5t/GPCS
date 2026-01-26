#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 16:38:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Method import BaseMethod
from .Operation import BaseOperation, BaseOperatingStep


class BaseMethodFactory:
    """
    The base class of factories for BaseMethod.
    """
    @staticmethod
    def createFromOperatingSteps(names: list[str], 
                                 descriptions: list[str]) -> BaseMethod:
        """
        Create a BaseMethod object from a list of named operating steps.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the short name for each step.
        descriptions : list[str]
            A list of strings representing the detailed description for each 
            step. The length of the list equals to the length of **names**.

        Returns
        -------
        BaseMethod
            A new BaseMethod object.
        """
        operation = BaseOperation([BaseOperatingStep(X, Y) 
                                   for X, Y in zip(names, descriptions)])
        return BaseMethod(0, '', operation)
