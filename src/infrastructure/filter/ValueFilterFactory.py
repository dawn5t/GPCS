#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov  8 11:51:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .ValueFilter \
    import BaseBinaryFilter, EqualityFilter, InequalityFilter, \
           GtFilter, LtFilter, GeFilter, LeFilter, InclusionFilter, \
           SubstringFilter, BaseTernaryFilter, LeGeRangeFilter, \
           LtGtRangeFilter, LeGtRangeFilter, LtGeRangeFilter, \
           ValueFilterClause, CompoundValueFilter


class BinaryFilterFactory:
    """
    The factory class of BaseBinaryFilter classes.
    """
    @staticmethod
    def createFromSymbol(name: str, symbol: str, 
                         value = None) -> BaseBinaryFilter:
        """
        Construct a BaseBinaryFilter object from a symbol.

        Parameters
        ----------
        symbol : str
            A string representing an operator in a filter.

        Returns
        -------
        BaseBinaryFilter
            A BaseBinaryFilter object indicated by the symbol.
        """
        for unit in (EqualityFilter, InequalityFilter, 
                     GtFilter, LtFilter, GeFilter, LeFilter, 
                     SubstringFilter, InclusionFilter):
            if unit.symbol == symbol:
                return unit(name, value)

class TernaryFilterFactory:
    """
    The factory class of BaseTernaryFilter classes.
    """
    @staticmethod
    def createFromBinaryFilters(filters: list[BaseBinaryFilter]) \
                               -> BaseTernaryFilter:
        """
        Construct a BaseTernaryFilter object from a list of BaseBinaryFilter 
        objects.

        Parameters
        ----------
        filters : list[BaseBinaryFilter]
            A list of BaseBinaryFilter objects that a BaseTernaryFilter shall 
            incompass.

        Returns
        -------
        BaseTernaryFilter or NoneType
            A BaseTernaryFilter object incompassing the given filters, or None 
            if no valid ternary filter can be created.
        """
        name = None
        lowerBound = None
        upperBound = None
        lowerBoundIncluded = False
        upperBoundIncluded = False
        for filter in filters:
            if isinstance(filter, GeFilter) or isinstance(filter, GtFilter):
                if lowerBound is None:
                    lowerBound = filter.value
                else:
                    lowerBound = max(lowerBound, filter.value)
                lowerBoundIncluded = isinstance(filter, GeFilter)
            elif isinstance(filter, LeFilter) or isinstance(filter, LtFilter):
                if upperBound is None:
                    upperBound = filter.value
                else:
                    upperBound = min(upperBound, filter.value)
                upperBoundIncluded = isinstance(filter, LeFilter)
            else:
                return None
            
            if name is None:
                name = filter.name
            else:
                if name != filter.name:
                    return None
    
        if name is None or lowerBound is None or upperBound is None:
            return None
        
        if lowerBoundIncluded:
            if upperBoundIncluded:
                return LeGeRangeFilter(name, lowerBound, upperBound)
            else:
                return LeGtRangeFilter(name, lowerBound, upperBound)
        else:
            if upperBoundIncluded:
                return LtGeRangeFilter(name, lowerBound, upperBound)
            else:
                return LtGtRangeFilter(name, lowerBound, upperBound)

class CompoundValueFilterFactory:
    """
    The factory class of CompoundValueFilter classes.
    """
    @staticmethod
    def createFromFilters(filters: list[tuple[str, str, object]]) \
                         -> CompoundValueFilter:
        """
        Construct a CompoundValueFilter object from a list of value filters.

        Parameters
        ----------
        symbols: list[tuple[str, str, object]]
            A list of tuples of (str, str, object) representing a set of 
            conjunctive clauses as filtering criteria.

        Returns
        -------
        CompoundValueFilter
            A CompoundValueFilter object indicated by the symbols.
        """
        binaryFilters = [BinaryFilterFactory.createFromSymbol(X[0], X[1], X[2]) 
                         for X in filters]
        
        # Group filters by their names
        filterGroups = [[Y for Y in binaryFilters if Y.name == X]
                        for X in set(X.name for X in binaryFilters)]
        
        # Try to merge filters
        validFilters = []
        for filters in filterGroups:
            if len(filters) == 1:
                validFilters.append(filters[0])
            else:
                mergedFilter = \
                    TernaryFilterFactory.createFromBinaryFilters(filters)
                if mergedFilter is not None:
                    validFilters.append(mergedFilter)
                else:
                    # Merging failed; use original filters instead
                    validFilters += filters
        
        return CompoundValueFilter([ValueFilterClause([X]) 
                                    for X in validFilters])
