#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri May 22 11:15:04 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .PropertyCollection import ConditionalProperty
from .PropertyModel import BasePropertyModel, StrengthPropertyModel


class BasePropertyModelFactory:
    """
    The base class of factories for BaseFunctionality.
    """
    @staticmethod
    def createFromProperty(property: ConditionalProperty) -> BasePropertyModel:
        """
        Create a BasePropertyModel from a specific conditional property.

        Parameters
        ----------
        property : ConditionalProperty
            A ConditionalProperty object from which the corresponding model 
            shall be created.

        Returns
        -------
        BasePropertyModel
            A new BasePropertyModel object.
        """
        if property.name == 'strength':
            return StrengthPropertyModel(properties = [property.clone()])
        return BasePropertyModel(properties = [property.clone()])
