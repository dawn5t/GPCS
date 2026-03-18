#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Nov 26 21:28:25 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseEntitySearch:
    """
    The virtual (mixin) class for searching entities in a database.
    """
    def searchByName(self, name: str) -> list[int]:
        """
        Search an entity by its name.

        Parameters
        ----------
        name : str
            A string representing the name of an entity.

        Returns
        -------
        list[int]
            A list of integers representing the identity of entities that 
            have the specified name.
        """
        raise NotImplementedError(BaseEntitySearch.searchByName)

class BasePartSearch(BaseEntitySearch):
    """
    The virtual (mixin) class for searching biological parts in a database.
    """
    def searchBySequence(self, sequence: str) -> list[int]:
        """
        Search a biological part by its sequence.

        Parameters
        ----------
        sequence : str
            A string representing the biological sequence of a part.

        Returns
        -------
        list[int]
            A list of integers representing the identity of parts that 
            have the specified sequence.
        """
        raise NotImplementedError(BasePartSearch.searchBySequence)
