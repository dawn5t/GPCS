#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jul 22 22:59:43 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Functionality import \
    BaseFunctionality, PromoterFunctionality, \
    RbsFunctionality, TerminatorFunctionality


class BaseFunctionalityFactory:
    """
    The base class of factories for BaseFunctionality.
    """
    @staticmethod
    def createFromName(name: str) -> BaseFunctionality:
        """
        Create a BaseFunctionality object based on the functionality name.

        Parameters
        ----------
        name : str
            The name of a functionality.

        Returns
        -------
        BaseFunctionality
            A new BaseFunctionality object.
        """
        name = name.strip().lower()
        if name == 'promoter':
            return PromoterFunctionality()
        elif name == 'rbs':
            return RbsFunctionality()
        elif name == 'terminator':
            return TerminatorFunctionality()
        else:
            return BaseFunctionality()
