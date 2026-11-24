#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Feb  5 16:00:13 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import datetime
from .DatetimeException import DateInvalidException


class Date:
    """
    The container class holding the date.
    """
    def __init__(self, timestamp: float = 0, formatString: str = '%Y-%m-%d'):
        """
        Initialize a Date object.

        Parameters
        ----------
        timestamp : float, optional
            A float representing a POSIX timestamp.
            The default is 0, i.e. the epoch time.
        formatString : str, optional
            A string indicating the format for converting the date to a string 
            representation of the date.
            The default is '%Y-%m-%d'.

        Returns
        -------
        None.
        """
        self.timestamp = timestamp
        self.formatString = formatString
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : object
            Another object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.timestamp == other.timestamp
    
    def __str__(self) -> str:
        """
        Get a string representation of the date.

        Returns
        -------
        str
            A string representing the  date.
        """
        date = datetime.datetime.fromtimestamp(self.timestamp)
        return date.strftime(self.formatString)
    
    @classmethod
    def fromString(cls, dateString: str, 
                   formatString: str = '%Y-%m-%d') -> "Date":
        """
        Construct a Date object from a string.

        When local midnight on the epoch day cannot be represented, restore
        that ISO calendar date using the existing default timestamp.

        Parameters
        ----------
        dateString : str
            A string representing a date.
        formatString : str, optional
            A string indicating the format of the date string.
            The default is '%Y-%m-%d'.

        Returns
        -------
        "Date"
            A new Date object constructed from the give date string.
        """
        try:
            parsedDate = datetime.datetime.strptime(dateString, formatString)
            try:
                timestamp = parsedDate.timestamp()
            except (OSError, OverflowError):
                if (formatString != '%Y-%m-%d' or
                        parsedDate.date() != datetime.datetime.fromtimestamp(0).date()):
                    raise
                timestamp = 0
        except ValueError:
            raise DateInvalidException(dateString, formatString)
        return Date(timestamp, formatString)

class DatetimeVersioning:
    """
    The class of versioning using date and time.
    """
    def __init__(self, formatString: str = '%Y%m%d%H%M%S'):
        """
        Initialize a DatetimeVersioning object.

        Parameters
        ----------
        formatString : str, optional
            A string representing the format of generated version numbers. 
            The default is '%Y%m%d%H%M%S'.

        Returns
        -------
        None.
        """
        self.formatString = formatString
    
    def now(self) -> str:
        """
        Get a version number corresponding to the current date and time.

        Returns
        -------
        str
            A string reprenting the current date and time.
        """
        return datetime.datetime.now().strftime(self.formatString)
    
    def getDateTime(self, version: str) -> datetime.datetime:
        """
        Parse the date and time from a given version number.

        Parameters
        ----------
        version : str
            A string representing the datetime-based version number.

        Returns
        -------
        datetime.datetime
            A datetime.datetime object containing the parsed date and time 
            represented by the specified version number.
        """
        try:
            return datetime.datetime.strptime(version, self.formatString)
        except ValueError:
            return datetime.datetime.fromtimestamp(0)
