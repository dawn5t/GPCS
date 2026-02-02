#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 26 16:38:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.file.Markdown import MarkdownFile
from .Method import BaseMethod
from .Operation import BaseOperation, BaseOperatingStep


class BaseMethodFactory:
    """
    The base class of factories for BaseMethod.
    """
    @staticmethod
    def createFromOperatingSteps(names: list[str], 
                                 descriptions: list[str]) -> BaseMethod:
        """
        Create a BaseMethod object from a list of named operating steps.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the short name for each step.
        descriptions : list[str]
            A list of strings representing the detailed description for each 
            step. The length of the list equals to the length of **names**.

        Returns
        -------
        BaseMethod
            A new BaseMethod object.
        """
        operation = BaseOperation([BaseOperatingStep(X, Y) 
                                   for X, Y in zip(names, descriptions)])
        return BaseMethod(0, '', operation)
    
    @staticmethod
    def createFromMarkdown(filename: str) -> BaseMethod:
        """
        Create a BaseMethod object from a markdown (.md) file.
        
        Parameters
        ----------
        filename : str
            The path to a markdown file containing the name and description of 
            a list of operating steps required by the method.
        
        Returns
        -------
        BaseMethod
            A new BaseMethod object.
        """
        file = MarkdownFile(filename)
        sections = file.parseSections()
        operations = [BaseOperatingStep(X.title, X.content.strip()) 
                      for X in sections if len(X.title) > 0]
        return BaseMethod(0, '', BaseOperation(operations))
