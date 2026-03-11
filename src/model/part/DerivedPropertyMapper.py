#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar  9 17:01:04 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .PropertyMapper import BasePropertyMapper
from model.quantity.Measure import BaseMeasure


class DerivedPropertyMapper(BasePropertyMapper):
    """
    The class for mapping measures to derived (compound) properties.
    """
    def __init__(self, targetProperties: list[str] = None, 
                 sourceMeasures: list[str] = None):
        """
        Initialize a DerivedPropertyMapper object.

        Parameters
        ----------
        targetProperties : list[str] or NoneType, optional
            The name of the target properties to which relevant measures are 
            associated (mapped), or None if the default property (i.e. 
            'strength') shall be mapped.
            The default is None.
        sourceMeasures : list[str] or NoneType, optional
            The name of the measures from which relevant measures could be 
            calculated, or None if all measures shall be mapped.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(targetProperties)
        self.sourceMeasures = sourceMeasures
    
    def setSourceMeasures(self, sourceMeasures: list[str]):
        """
        Set the target properties to map.

        Parameters
        ----------
        sourceMeasures : list[str] or NoneType
            The name of the measures from which relevant measures could be 
            calculated, or None if all measures shall be mapped.

        Returns
        -------
        None.
        """
        self.sourceMeasures = sourceMeasures
    
    def namesFromMeasures(self, measures: list[BaseMeasure]) -> \
                         dict[str, list[BaseMeasure]]:
        """
        Overrides BasePropertyMapper.namesFromMeasures().
        """
        if self.sourceMeasures is None:
            return super().namesFromMeasures(measures)
        return {X: [X for X in measures if X.name in self.sourceMeasures] 
                for X in self.targetProperties}

class StrengthMapper(DerivedPropertyMapper):
    """
    The class for mapping measures to strength properties.
    """
    def __init__(self, strengthMeasure: str = 'strength', 
                 normalizingMeasure: str = 'concentration'):
        """
        Initialize a StrengthMapper object.

        Parameters
        ----------
        targetProperties : list[str] or NoneType, optional
            The name of the target properties to which relevant measures are 
            associated (mapped), or None if the default property (i.e. 
            'strength') shall be mapped.
            The default is None.
        strengthMeasure : str, optional
            A strings indicating the name of measures used to quantify 
            the strength property, or None if the default measure name 
            (i.e. 'strength') shall be used.
            The default is None.
        normalizingMeasure : str, optional
            A strings indicating the name of measures used to normalize  
            the strength property given by **strengthMeasure**, or None 
            if the default measure name (i.e. 'concentration') shall be used.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(['strength'], [strengthMeasure, normalizingMeasure])
    
    def filterStrengthMeasures(self, measures: list[BaseMeasure]) -> \
                              list[BaseMeasure]:
        """
        Select the measures for quantifying the strength property.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of BaseMeasure objects to filter.

        Returns
        -------
        list[BaseMeasure]
            A list of BaseMeasure objects indicating the subset of 
            **measures** that can be used to quantify the strength property.
        """
        return [X for X in measures if X.name == self.sourceMeasures[0]]
    
    def filterNormalizingMeasures(self, measures: list[BaseMeasure]) -> \
                                 list[BaseMeasure]:
        """
        Select the measures for normalizing the strength property.

        Parameters
        ----------
        measures : list[BaseMeasure]
            A list of BaseMeasure objects to filter.

        Returns
        -------
        list[BaseMeasure]
            A list of BaseMeasure objects indicating the subset of 
            **measures** that can be used to normalize the strength property.
        """
        if len(self.sourceMeasures) > 1:
            return [X for X in measures if X.name == self.sourceMeasures[1]]
        return []
