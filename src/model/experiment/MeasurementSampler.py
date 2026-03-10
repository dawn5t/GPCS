#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Mar 10 15:29:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from .Measurement import BaseMeasurement


class BaseSampler:
    """
    The base virtual (mixin) class for selecting samples.
    """
    def group(self, samples: list) -> dict[object, list]:
        """
        Organize samples into groups.

        Parameters
        ----------
        samples : list
            A list of objects representing the samples to group.

        Returns
        -------
        dict[object, list]
            A dictionary of hashable objects pointing to lists of objects 
            reprenting the groupped samples and their identities.
            The length of the dictionary equals to the number of groups, and 
            the length of the list equals to the size of each group.
        """
        return {str(i): [X] for i, X in enumerate(samples)}

class BaseMeasurementSampler(BaseSampler):
    """
    The base class for selecting measurements by their environment conditions.
    """
    def group(self, samples: list[BaseMeasurement]) \
             -> dict[BaseEnvironment, list[BaseMeasurement]]:
        """
        Overrides BaseSampler.group().
        """
        environments = set(X.environment for X in samples)
        return {X: [Y for Y in samples if Y.environment == X] 
                for X in environments}
