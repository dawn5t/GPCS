#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Sep 14 11:10:17 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.reference.ReferenceCollection import ReferenceList
from .Context import BaseContext
from .Unit import TranscriptionUnit


class TranscriptionalContext(BaseContext):
    """
    The container class for transcriptional context of genetic parts.
    """
    def __init__(self, ID: int, host: str, unit: TranscriptionUnit, 
                 name: str = '', references: ReferenceList = None):
        """
        Initialize a TranscriptionalContext object.

        Parameters
        ----------
        ID : int
            The identity of the context.
        host : str
            The name of the species that transcribes genetic parts.
        unit: TranscriptionUnit
            The core unit of transcription in the context.
        name : str, optional
            The name of the context. The default is an empty string.
        references : ReferenceList or NoneType, optional
            A list of references to the context, or None if no known reference.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(ID, 'transcription', host, name, references, unit)
