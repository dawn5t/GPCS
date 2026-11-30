#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 20:23:16 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Genbank import GenbankFile
from infrastructure.file.Snapgene import SnapgeneFile
from infrastructure.reference.ReferenceCollection import ReferenceList
from infrastructure.search.Entity import BasePartSearch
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
        return [*BaseUnitFactory.availableUnit(), 'other']
    
    @staticmethod
    def createFromFile(contextType: str, unitFilename: str, 
                       referenceFilename: str) -> BaseContext:
        """
        Create a BaseContext object from data files.

        Parameters
        ----------
        contextType : str
            A string indicating the type of the context to create.
        unitFilename : str
            A string representing the path to a JSON file containing 
            the component units of the context.
        referenceFilename : str
            A string representing the path to a JSON file containing 
            the reference items of the context.

        Returns
        -------
        BaseContext
            A new BaseContext object.
        """
        if contextType not in BaseContextFactory.availableType():
            raise ContextTypeUnsupportedException(contextType)
        
        # Read the component unit
        unit = BaseUnitFactory.createFromFile(contextType, unitFilename)
        
        # Read the associated references
        with open(referenceFilename, 'r') as referenceFile:
            references = ReferenceList.fromJSON(referenceFile.read())
        
        if contextType == 'replication':
            return ReplicationalContext(0, '', unit, '', references)
        elif contextType == 'transcription':
            return TranscriptionalContext(0, '', unit, '', references)
        elif contextType == 'translation':
            return TranslationalContext(0, '', unit, '', references)
        else:
            return BaseContext(0, contextType, '', references=references, unit=unit)
    
    @staticmethod
    def dumpToDataFile(context: BaseContext, unitFilename: str, 
                       referenceFilename: str):
        """
        Write a context to data files.

        Parameters
        ----------
        context : BaseContext
            The BaseContext to write to file.
        unitFilename : str
            Path to write the component units.
        referenceFilename : str
            Path to write the reference items.

        Returns
        -------
        None
        """
        BaseUnitFactory.dumpToDataFile(context.unit, unitFilename)
        
        with open(referenceFilename, 'w') as file:
            file.write(context.references.toJSON())
    
    @staticmethod
    def createFromSequenceFile(filename: str, fileType: str, 
                               contextType: str, host: str, 
                               name: str = '', startFeature: str = '', 
                               stopFeature: str = '', 
                               qualifierKey: str = 'label', 
                               partMapper: BasePartSearch = None, 
                               references: ReferenceList = None) \
                              -> BaseContext:
        """
        Create a BaseContext object from a sequence file.

        Parameters
        ----------
        filename : str
            The path to a sequence file containing a gene sequence and its 
            annotations (qualifiers).
        fileType : str
            A string of either "genbank" or "snapgene", indicating the type 
            of the sequence file.
        contextType : str
            A string indicating the type of the context to register.
        host : str
            The name of the species that provide the context.
        name : str, optional
            The name of the context to register.
            The default is an empty string, i.e. try to determine the context 
            name from the sequence file.
        startFeature : str, optional
            The name of the feature at the beginning of the context, as 
            specified by the value of qualifiers associated with the feature.
            The default is an empty string, i.e. the context begins at 
            the beginning of the first sequence in the sequence file.
        stopFeature : str, optional
            The name of the feature at the end of the context, as 
            specified by the value of qualifiers associated with the feature.
            The default is an empty string, i.e. the context ends at the end 
            of the first sequence in the sequence file.
        qualifierKey : str, optional
            The key of the qualifier associated with the features in 
            the sequence file.
            The default is "label".
        partMapper : BasePartSearch or NoneType, optional
            A BasePartSearch object providing the part searching service for 
            creating reference items for component units, or None if no 
            reference shall be created for component units.
            The default is None.
        references : ReferenceList or NoneType, optional
            A list of references to the context, or None if no known reference.
            The default is None.

        Returns
        -------
        BaseContext
            A new BaseContext object.
        """
        if contextType not in BaseContextFactory.availableType():
            raise ContextTypeUnsupportedException(contextType)
        
        # Extract gene sequences from the sequence file
        if fileType == 'snapgene':
            file = SnapgeneFile(filename)
        else:
            file = GenbankFile(filename)
        records = file.getFeatureGroupByQualifier(startFeature, stopFeature, 
                                                  qualifierKey)
        if len(records) == 0 or len(records[0].features) == 0:
            raise ContextNotFoundInFileException(startFeature, stopFeature)
        
        if len(name) == 0:
            name = records[0].locus
            
        unit = BaseUnitFactory.createFromSequenceFeatures(records[0].features, 
                                                          contextType, name, 
                                                          qualifierKey, 
                                                          partMapper)
        
        if contextType == 'replication':
            return ReplicationalContext(0, host, unit, name, references)
        elif contextType == 'transcription':
            return TranscriptionalContext(0, host, unit, name, references)
        elif contextType == 'translation':
            return TranslationalContext(0, host, unit, name, references)
        else:
            return BaseContext(0, contextType, host, name, references, unit)
    
    @staticmethod
    def createFromSequenceFiles(filenames: list[str], fileType: str, 
                                contextType: str, host: str, 
                                name: str = '', startFeature: str = '', 
                                stopFeature: str = '', 
                                qualifierKey: str = 'label', 
                                partMapper: BasePartSearch = None, 
                                references: ReferenceList = None) \
                                -> BaseContext:
        """
        Create a BaseContext object from one or multiple sequence files.

        Parameters
        ----------
        filenames : str
            A list of strings representing the path to one or multiple 
            sequence files, each containing a gene sequence and its 
            annotations (qualifiers).
        fileType : str
            A string of either "genbank" or "snapgene", indicating the type 
            of all sequence files.
        contextType : str
            A string indicating the type of the context to register.
        host : str
            The name of the species that provide the context.
        name : str, optional
            The name of the context to register.
            The default is an empty string, i.e. try to determine the context 
            name from the sequence files.
        startFeature : str, optional
            The name of the feature at the beginning of the context, as 
            specified by the value of qualifiers associated with the feature.
            The default is an empty string, i.e. the context begins at 
            the beginning of the first sequence in the sequence file.
        stopFeature : str, optional
            The name of the feature at the end of the context, as 
            specified by the value of qualifiers associated with the feature.
            The default is an empty string, i.e. the context ends at the end 
            of the first sequence in the sequence file.
        qualifierKey : str, optional
            The key of the qualifier associated with the features in 
            the sequence file.
            The default is "label".
        partMapper : BasePartSearch or NoneType, optional
            A BasePartSearch object providing the part searching service for 
            creating reference items for component units, or None if no 
            reference shall be created for component units.
            The default is None.
        references : ReferenceList or NoneType, optional
            A list of references to the context, or None if no known reference.
            The default is None.

        Returns
        -------
        BaseContext
            A new BaseContext object.
        """
        if len(filenames) == 1:
            return BaseContextFactory.createFromSequenceFile(
                filenames[0], fileType, contextType, host, name, 
                startFeature, stopFeature, qualifierKey, partMapper,references)
        
        contexts = [BaseContextFactory.
                    createFromSequenceFile(X, fileType, contextType, host, 
                                           startFeature = startFeature, 
                                           stopFeature = stopFeature, 
                                           qualifierKey = qualifierKey, 
                                           partMapper = partMapper) 
                    for X in filenames]
        subunits = [X.unit for X in contexts]
        unit = BaseUnitFactory.createFromMultipleUnit(subunits, name)
        
        if len(name) == 0:
            name = unit.name
        if contextType == 'replication':
            return ReplicationalContext(0, host, unit, name, references)
        elif contextType == 'transcription':
            return TranscriptionalContext(0, host, unit, name, references)
        elif contextType == 'translation':
            return TranslationalContext(0, host, unit, name, references)
        else:
            return BaseContext(0, contextType, host, name, references, unit)
