#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 16:52:11 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .PropertyCollection import ConditionalProperty
from .PropertyModel import BasePropertyModel, StrengthPropertyModel


class BaseFunctionality:
    """
    The base class of part functionality.
    """
    def __init__(self, name: str = ''):
        """
        Initialize a BaseFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality.
            The default is an empty string, i.e. unknown type of functionality.

        Returns
        -------
        None.
        """
        self.name = name
        self.names: list[str] = list()
        self.models: list[BasePropertyModel] = list()
    
    def allPropertyNames(self) -> set[str]:
        """
        Get the name of all properties associated with the functionality.
        
        Returns
        -------
        set[str]
            A set of strings representing the name of all properties.
        """
        return set(Y for X in self.models for Y in X.getAllPropertyNames())
    
    def defaultPropertyName(self) -> str:
        """
        Get the name of the default property associated with the functionality.

        Returns
        -------
        str
            A string representing the name of the default property, 
            or an empty string if no property.
        """
        if len(self.models) > 0:
            return next(iter(X.name for X in self.models[0].properties), '')
        return ''
    
    def getProperty(self, propertyName: str, modelName: str = '') \
                   -> ConditionalProperty:
        """
        Get a property by its name.

        Parameters
        ----------
        propertyName : str
            The name of the property to retrieve.
        modelName : str, optional
            The name of the model that the property is managed.
            The default is an empty string, i.e. use the first available model.

        Returns
        -------
        ConditionalProperty
            A ConditionalProperty object holding the conditional property of 
            the given name and managed by the given model.
        """
        for model in self.models:
            if len(modelName) == 0 or modelName == model.name:
                property = model.getProperty(propertyName)
                if property is not None:
                    return property
        return ConditionalProperty()
    
    def hasProperty(self, name: str) -> bool:
        """
        Check if a property of specific name is associated with 
        the functionality.

        Parameters
        ----------
        name : str
            The name of the property to check.

        Returns
        -------
        bool
            Whether a property of the given name is associated with 
            the functionality.
        """
        return any(X.hasProperty(name) for X in self.models)

class PromoterFunctionality(BaseFunctionality):
    """
    The functionality class for promoters.
    """
    def __init__(self, name: str = 'Promoter'):
        """
        Initialize a PromoterFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality. The default is 'Promoter'.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.names.append('Promoter')
        self.models = [StrengthPropertyModel()]

class RbsFunctionality(BaseFunctionality):
    """
    The functionality class for ribosome binding sites (RBS) or 
    5' untranslated region (5' UTR).
    """
    def __init__(self, name: str = 'RBS'):
        """
        Initialize a RbsFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality. The default is 'RBS'.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.names.append('RBS')
        self.models = [StrengthPropertyModel()]

class TerminatorFunctionality(BaseFunctionality):
    """
    The functionality class for promoters.
    """
    def __init__(self, name: str = 'Terminator'):
        """
        Initialize a TerminatorFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality. The default is 'Terminator'.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.names.append('Terminator')
        self.models = [StrengthPropertyModel()]

class CdsFunctionality(BaseFunctionality):
    """
    The functionality class for coding sequences (CDS).
    """
    def __init__(self, name: str = 'CDS'):
        """
        Initialize a CdsFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality. The default is 'CDS'.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.names.append('CDS')

class EnzymeFunctionality(CdsFunctionality):
    """
    The functionality class for enzymes.
    """
    def __init__(self, name: str = 'Enzyme'):
        """
        Initialize an EnzymeFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality. The default is 'Enzyme'.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.names.append('Enzyme')

class TranscriptionFactorFunctionality(CdsFunctionality):
    """
    The functionality class for transcription factors (TF).
    """
    def __init__(self, name: str = 'TF'):
        """
        Initialize a TranscriptionFactorFunctionality object.

        Parameters
        ----------
        name : str, optional
            The name of the functionality. The default is 'TF'.

        Returns
        -------
        None.
        """
        super().__init__(name)
        self.names.append('TF')
