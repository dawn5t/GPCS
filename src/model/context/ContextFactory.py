#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 20:23:16 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Genbank import GenbankFile
from .Context import BaseContext
from .ContextException import \
    ContextTypeUnsupportedException, ContextNotFoundInFileException
from .Replication import ReplicationalContext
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
        
        if contextType == 'replication':
            return ReplicationalContext(0, '', unit)
        elif contextType == 'transcription':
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
    
    @staticmethod
    def createFromGenbank(genbankFilename: str, contextType: str, host: str, 
                          name: str = '', startFeature: str = '', 
                          stopFeature: str = '', qualifierKey: str = 'label', 
                          referenceID: str = '') -> BaseContext:
        """
        Create a BaseContext object from a Genbank file.

        Parameters
        ----------
        genbankFilename : str
            The path to a Genbank file containing a gene sequence and its 
            annotations (qualifiers).
        contextType : str
            A string indicating the type of the context to register.
        host : str
            The name of the species that provide the context.
        name : str, optional
            The name of the context to register.
            The default is an empty string, i.e. try to determine the context 
            name from the Genbank file.
        startFeature : str, optional
            The name of the feature at the beginning of the context, as 
            specified by the value of qualifiers associated with the feature.
            The default is an empty string, i.e. the context begins at 
            the beginning of the first sequence in the Genbank file.
        stopFeature : str, optional
            The name of the feature at the end of the context, as 
            specified by the value of qualifiers associated with the feature.
            The default is an empty string, i.e. the context ends at the end 
            of the first sequence in the Genbank file.
        qualifierKey : str, optional
            The key of the qualifier associated with the features in 
            the Genbank file.
            The default is "label".
        referenceID : str, optional
            The unique identifier referred by the context.
            The default is an empty string, i.e. no reference is available.

        Returns
        -------
        BaseContext
            A new BaseContext object.
        """
        if contextType not in BaseContextFactory.availableType():
            raise ContextTypeUnsupportedException(contextType)
        
        # Extract gene sequences from the Genbank file
        file = GenbankFile(genbankFilename)
        records = file.getFeatureGroupByQualifier(startFeature, stopFeature, 
                                                  qualifierKey)
        if len(records) == 0 or len(records[0].features) == 0:
            raise ContextNotFoundInFileException(startFeature, stopFeature)
        
        if len(name) == 0:
            name = records[0].locus
            
        unit = BaseUnitFactory.createFromGenbankFeatures(records[0].features, 
                                                         contextType)
        
        if contextType == 'replication':
            return ReplicationalContext(0, host, unit, name, referenceID)
        elif contextType == 'transcription':
            return TranscriptionalContext(0, host, unit, name, referenceID)
        elif contextType == 'translation':
            return TranslationalContext(0, host, unit, name, referenceID)
        else:
            return BaseContext(0, contextType, host, name, referenceID, unit)
