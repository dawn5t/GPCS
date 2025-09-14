#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 20:23:16 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Context import BaseContext
from .ContextException import ContextTypeUnsupportedException
from .Transcription import TranscriptionalContext
from .Translation import TranslationalContext
from .UnitFactory import BaseUnitFactory


class BaseContextFactory:
    """
    The factory class for BaseContext.
    """
    @staticmethod
    def availableType() -> list[str]:
        """
        Get the supported types of context.

        Returns
        -------
        list[str]
            A list of string representing the supported genetic contexts.
        """
        return BaseUnitFactory.availableUnit()
    
    @staticmethod
    def createFromFile(contextType: str, unitFilename: str) -> BaseContext:
        """
        Create a BaseContext object from data files.

        Parameters
        ----------
        contextType : str
            A string indicating the type of the context to create.
        unitFilename : str
            A string representing the path to a JSON file containing 
            the component units of the context.

        Returns
        -------
        BaseContext
            A new BaseContext object.
        """
        if contextType not in BaseContextFactory.availableType():
            raise ContextTypeUnsupportedException(contextType)
        
        # Read the component unit
        unit = BaseUnitFactory.createFromFile(contextType, unitFilename)
        
        if contextType == 'transcription':
            return TranscriptionalContext(0, '', unit)
        elif contextType == 'translation':
            return TranslationalContext(0, '', unit)
        else:
            return BaseContext(0, '', unit)
    
    @staticmethod
    def dumpToDataFile(context: BaseContext, unitFilename: str):
        """
        Write a context to data files.

        Parameters
        ----------
        context : BaseContext
            The BaseContext to write to file.
        unitFilename : str
            Path to write the component units.

        Returns
        -------
        None
        """
        BaseUnitFactory.dumpToDataFile(context.unit, unitFilename)
