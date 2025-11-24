#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov  8 11:51:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .ValueFilter \
    import BaseBinaryFilter, EqualityFilter, InequalityFilter, \
           GtFilter, LtFilter, GeFilter, LeFilter, InclusionFilter, \
           SubstringFilter, ValueFilterClause, CompoundValueFilter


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
        return CompoundValueFilter([ValueFilterClause(
                                        [BinaryFilterFactory.createFromSymbol(
                                            X[0], X[1], X[2])])
                                    for X in filters])
