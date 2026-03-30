#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Feb  5 16:00:13 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import datetime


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
