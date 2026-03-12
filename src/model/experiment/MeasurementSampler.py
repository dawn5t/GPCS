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
    The base class for selecting measurements.
    """
    def group(self, samples: list[BaseMeasurement]) \
             -> dict[str, list[BaseMeasurement]]:
        """
        Overrides BaseSampler.group().
        """
        sampleIDs = set(X.sampleID for X in samples)
        return {X: [Y for Y in samples if Y.sampleID == X] for X in sampleIDs}
    
    def groupByEnvironment(self, samples: list[BaseMeasurement]) \
                          -> dict[BaseEnvironment, list[BaseMeasurement]]:
        """
        Organize measurements into groups by their environment conditions.

        Parameters
        ----------
        samples : list
            A list of BaseMeasurement objects representing the measurements 
            to group.

        Returns
        -------
        dict[str, list[BaseMeasurement]]
            A dictionary of strings pointing to lists of BaseMeasurement 
            objects reprenting the name of relevant properties and 
            the corresponding measurements. The length of the dictionary 
            equals to the number of groups, and
        """
        environments = set(X.environment for X in samples)
        return {X: [Y for Y in samples if Y.environment == X] 
                for X in environments}
    
    def sampleEnvironmentalBackground(self, samples: list[BaseMeasurement], 
                                      references: list[BaseMeasurement]=None)\
                                     -> list[BaseMeasurement]:
        """
        Select measurements as environmental background samples.

        Parameters
        ----------
        samples : list[BaseMeasurement]
            A list of BaseMeasurement objects representing the measurements 
            to select from.
        references : list[BaseMeasurement] or NoneType, optional
            A list of BaseMeasurement objects associated with reference 
            environmental conditions to which background samples are in 
            contrast.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects representing the environmental 
            background samples.
        """
        if len(references) == 0:
            return samples
        
        environments = [X.environment for X in references]
        commonEnvironment = environments[0]
        for environment in environments[1:]:
            commonEnvironment = commonEnvironment.intersection(environment)
        
        commonConditionNames = set(Y 
                                   for X in environments 
                                   for Y in X.conditionNames())
        diversedConditionNames = set(X for X in commonConditionNames 
                                     if any(Y[X] != environments[0][X] 
                                            for Y in environments[1:]))
        if len(diversedConditionNames) > 0:
            diverseEnvironments = environments.copy()
            for i, environment in enumerate(diverseEnvironments):
                for name in environment.conditionNames():
                    if name not in diversedConditionNames:
                        environment = environment.removeCondition(name)
                        diverseEnvironments[i] = environment
        
        matchedSamples = []
        for sample in samples:
            conditionNames = set(sample.environment.conditionNames())
            if any(X in conditionNames and 
                   commonEnvironment[X] != sample.environment[X] 
                   for X in conditionNames):
                # The sample has an environmental condition that differs from 
                # the common environment among references
                matchedSamples.append(sample)
            elif len(diversedConditionNames) > 0 and \
                 not (conditionNames.issuperset(diversedConditionNames) and 
                      any(sample.environment.includes(Y) 
                          for Y in diverseEnvironments)):
               # The sample has not defined all diversed environmental 
               # conditions with respect to the references, or has any value 
               # for these conditions that differs from the references
               matchedSamples.append(sample)
        
        return matchedSamples
    
    def sampleGeneticBackground(self, samples: list[BaseMeasurement], 
                                references: list[BaseMeasurement] = None) \
                               -> list[BaseMeasurement]:
        """
        Select measurements as genetic background samples.

        Parameters
        ----------
        samples : list[BaseMeasurement]
            A list of BaseMeasurement objects representing the measurements 
            to select from.
        references : list[BaseMeasurement] or NoneType, optional
            A list of BaseMeasurement objects associated with reference genes 
            to which background samples are in contrast.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects representing the genetic 
            background samples.
        """
        if len(references) == 0:
            return samples
        
        if any(X.gene is None for X in references):
            return []
        
        contextIDs = set(X.gene.contextID for X in references)
        commonPartIDs = [X for X in references[0].gene.partIDs 
                         if all(X in Y.gene.partIDs for Y in references[1:])]
        return [X for X in samples 
                if X.gene is None or 
                   X.gene.contextID not in contextIDs and 
                   all(Y not in commonPartIDs for Y in X.gene.partIDs)]
    
    def sampleBackground(self, samples: list[BaseMeasurement], 
                         references: list[BaseMeasurement] = None) \
                        -> list[BaseMeasurement]:
        """
        Select measurements as background (negative control) samples.

        Parameters
        ----------
        samples : list[BaseMeasurement]
            A list of BaseMeasurement objects representing the measurements 
            to select from.
        references : list[BaseMeasurement] or NoneType, optional
            A list of BaseMeasurement objects representing the reference 
            (positive control) samples to which background samples are 
            in contrast.

        Returns
        -------
        list[BaseMeasurement]
            A list of BaseMeasurement objects representing the background 
            samples.
        """
        samples = self.sampleGeneticBackground(samples, references)
        return self.sampleEnvironmentalBackground(samples, references)
