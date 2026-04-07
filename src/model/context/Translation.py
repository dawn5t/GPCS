#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:42:05 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from .Context import BaseContext
from .Unit import TranslationUnit


class TranslationalContext(BaseContext):
    """
    The container class for translational context of genetic parts.
    """
    def __init__(self, ID: int, host: str, unit: TranslationUnit, 
                 name: str = '', references: ReferenceList = None):
        """
        Initialize a TranslationalContext object.

        Parameters
        ----------
        ID : int
            The identity of the context.
        host : str
            The name of the species that translate RNAs.
        unit: TranslationUnit
            The core unit of translation in the context.
        name : str, optional
            The name of the context. The default is an empty string.
        references : ReferenceList or NoneType, optional
            A list of references to the context, or None if no known reference.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(ID, 'translation', host, name, references, unit)
