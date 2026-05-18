#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon May 18 10:19:54 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import io
from .FileException import FileEncodingUnknownException


class FileEncodingContextManager:
    """
    The context manager class for file opened with optional encodings.
    """
    def __init__(self, filename: str, encodings: list[str]):
        """
        Initialize a FileEncodingContextManager object.

        Parameters
        ----------
        filename : str
            The name of the file to open.
        encodings : list[str]
            A list of strings representing the possible encodings for parsing 
            the file.

        Returns
        -------
        None.

        """
        self.file = None
        self.filename = filename
        self.encodings = encodings
    
    def __enter__(self) -> io.TextIOWrapper:
        """
        Enter a file operation context with the context manager.

        Returns
        -------
        io.TextIOWrapper
            An io.TextIOWrapper object representing the file opened in text 
            mode with one of the given encoding.
        """
        encodings = []
        for encoding in self.encodings:
            try:
                self.file = open(self.filename, 'r', encoding = encoding)
                encodings.append(self.file.encoding)
                self.file.read()
                self.file.seek(0)
                return self.file
            except UnicodeDecodeError:
                pass
        raise FileEncodingUnknownException(self.filename, encodings)
    
    def __exit__(self, exceptionType: type, exceptionValue: Exception, 
                 traceback: object) -> bool:
        """
        Exit a runtime context.

        Parameters
        ----------
        exceptionType : type
            A type object indicating the type of an exception raised in 
            the context.
        exceptionValue : object
            An object representing the value of the exception raised.
        traceback : object
            A types.TracebackType object representing the traceback 
            information associated with the exception.

        Returns
        -------
        bool
            Whether the exception raised in the context has been handled.
        """
        if self.file is not None:
            self.file.close()
        return False
