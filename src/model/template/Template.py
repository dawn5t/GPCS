#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Feb  7 16:32:44 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Metadata import MetadataList


class BaseTemplate:
    """
    The base class for templates.
    """
    def __init__(self, ID: int, name: str, templateType: str, subtype:str = '',
                 description: str = '', metadata: MetadataList = None):
        """
        Initialize a BaseTemplate object.

        Parameters
        ----------
        ID : int
            The identity of the template.
        name : str
            A string representing the name of the template.
        templateType : str
            A string representing the type of the template.
        subtype : str, optional
            A string representing the subtype of the template.
            The default is an empty string.
        description : str, optional
            A string representing the description of the template.
            The default is an empty string.
        metadata : MetadataList or NoneType, optional
            A MetadataList object holding the meta-data about the template, 
            or None if no meta-data is available.
            The default is None.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.name = name
        self.templateType = templateType
        self.subtype = subtype
        self.description = description
        self.metadata = metadata or MetadataList([])
