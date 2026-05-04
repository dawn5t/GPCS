#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 16:52:11 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from .PropertyCollection import ConditionalProperty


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
        self.properties: dict[str, ConditionalProperty] = dict()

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
        self.properties['strength'] = ConditionalProperty('strength', dict())
    
    def strength(self, environment: BaseEnvironment = None) \
                -> list[BaseMeasure]:
        """
        Get the transcriptional strength of a promoter.
        
        Parameters
        ----------
        environment : BaseEnvironment, optional
            The experimental conditions under which the strength is determined.
            The default is None, i.e. use the default experimental condition.
        
        Returns
        -------
        list[BaseMeasure]
            A list of BaseMeasure representing the strength of the promoter 
            presented in various measures.
        """
        return self.properties['strength'].getProperties(environment)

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
        self.properties['strength'] = ConditionalProperty('strength', dict())
    
    def strength(self, environment: BaseEnvironment = None) \
                -> list[BaseMeasure]:
        """
        Get the translational strength of an RBS.
        
        Parameters
        ----------
        environment : BaseEnvironment, optional
            The experimental conditions under which the strength is determined.
            The default is None, i.e. use the default experimental condition.
        
        Returns
        -------
        list[BaseMeasure]
            A list of BaseMeasure representing the strength of the RBS 
            presented in various measures.
        """
        return self.properties['strength'].getProperties(environment)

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
        self.properties['strength'] = ConditionalProperty('strength', dict())
    
    def strength(self, environment: BaseEnvironment = None) \
                -> list[BaseMeasure]:
        """
        Get the terminational strength of a terminator.
        
        Parameters
        ----------
        environment : BaseEnvironment, optional
            The experimental conditions under which the strength is determined.
            The default is None, i.e. use the default experimental condition.
        
        Returns
        -------
        list[BaseMeasure]
            A list of BaseMeasure representing the strength of the terminator 
            presented in various measures.
        """
        return self.properties['strength'].getProperties(environment)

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
        self.properties['efficiency'] = ConditionalProperty('efficiency', 
                                                            dict())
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
