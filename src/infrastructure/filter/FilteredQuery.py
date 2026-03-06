#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Mar  6 12:01:11 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class BaseFilteredQuery:
    """
    The virtual (mixin) class for searching entities with filters (criteria).
    """
    def availableFilters(self) -> list[str]:
        """
        Get the name of available filters (field names).

        Returns
        -------
        list[str]
            A list of string representing the field names that can be used in 
            building filters for previewing items.
        """
        raise NotImplementedError(FilteredQuery.availableFilters)
    
    def valueType(self, name: str) -> type:
        """
        Get the type of value for a specific field to filter.

        Parameters
        ----------
        name : str
            The name of a field.

        Returns
        -------
        type
            The type of values for the given field.
        """
        raise NotImplementedError(FilteredQuery.valueType)
