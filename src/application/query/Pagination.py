#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Oct 29 12:22:39 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import math


class PaginationOption:
    """
    The container class holding the options of paginating query results.
    """
    def __init__(self, index: int = 0, size: int = 100):
        """
        Initialize a PaginationOption object.

        Parameters
        ----------
        index : int, optional
            The index of the page to show. The default is 0.
        size : int, optional
            The size of each page. The default is 100.

        Returns
        -------
        None.
        """
        self.index = index
        self.size = size
    
    def start(self) -> int:
        """
        Get the index of the first item given the option.

        Returns
        -------
        int
            The index of the first matched item.
        """
        return self.index * self.size
    
    def stop(self) -> int:
        """
        Get the index of the last item given the option.

        Returns
        -------
        int
            The index of the first matched item.
        """
        if self.size > 0:
            return (self.index + 1) * self.size - 1
        return 0

class PaginationResult:
    """
    The container class holding the result of a pagination for a query.
    """
    def __init__(self, pageCount: int, pageIndex: int = 0, itemCount: int = 0, 
                 start: int = 0, stop: int = 100):
        """
        Initialize a PaginationResult object.

        Parameters
        ----------
        pageCount : int, optional
            The total number of pages.
        pageIndex: int
            The index of the requested page.
        pageCount : int, optional
            The total number of matched items.
        start : int, optional
            The index of the first matched item that is included.
            The default is 0, i.e. including from the 1st matched item.
        stop : int, optional
            The index of the last matched item that is included.
            The default is 100, including until the 100th matched item.

        Returns
        -------
        None.
        """
        self.pageCount = pageCount
        self.pageIndex = pageIndex
        self.itemCount = itemCount
        self.start = start
        self.stop = stop
    
    @classmethod
    def fromOptionAndResult(ClassType, option: PaginationOption, items: list, 
                            totalItemCount: int) -> "PaginationResult":
        """
        Construct a PaginationResult object from a pagination option and 
        a list of queried items.

        Parameters
        ----------
        option : PaginationOption
            A PaginationOption object holding the option of pagination.
        items : list
            A list of object representing the result of the query.
        totalItemCount : int
            The total number of matched items.

        Returns
        -------
        PaginationResult
            A PaginationResult object holding the pagination result.
        """
        if len(items) == 0:
            return PaginationResult(0)
        startIndex = option.index * option.size
        return ClassType(pageCount = math.ceil((totalItemCount - 1) / 
                                               option.size),
                         pageIndex = option.index, itemCount = totalItemCount, 
                         start = startIndex, stop = startIndex + len(items))
