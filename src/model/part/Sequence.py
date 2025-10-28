#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 12:03:00 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class PartSequence:
    """
    The container class for part sequences.
    """
    def __init__(self, sequence = '', start = None, 
                 insertStart = 0, insertStop = None):
        """
        Initialize a PartSequence object.

        Parameters
        ----------
        sequence : str, optional
            The sequence in the part. The default is an empty string.
        start : int or NoneType, optional
            An integer indicating the conventional start site (+1 position) 
            along the given sequence (0-based).
            The default is None, i.e. the +1 position is not included 
            in the sequence.
        insertStart : int, optional
            An integer indicating the start position of the insert sequence 
            along the given sequence (0-based).
            The default is 0.
        insertStop : int or NoneType, optional
            An integer indicating the stop position of the insert sequence 
            along the given sequence (0-based).
            The default is None, i.e. the last position on *sequence*.

        Returns
        -------
        None.
        """
        self.sequence = self.regularizeSequence(sequence)
        self.start = start
        self.insertStart = insertStart
        self.insertStop = insertStop
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : BaseTranscriptionUnit
            A BaseTranscriptionUnit object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               self.sequence == other.sequence and \
               self.start == other.start
    
    def __getitem__(self, position: int) -> str:
        """
        Get the character at a given position relative to the +1 position.

        Parameters
        ----------
        position : int or slice
            An integer indicating the 0-based position relative to the +1 
            position, or a slice object indicating the start, stop and step 
            of a position range along the part sequence.
        
        Raises
        ------
        IndexError
            Raised when the position is an integer and the index is beyond 
            the defined range of part sequence.
        ValueError
            Raised when the position is of slice type and the step is 0.

        Returns
        -------
        str
            A character at the given position, or a sequence string in 
            the given range.
        """
        totalLength = len(self.sequence)
        
        if isinstance(position, slice):
            if position.step == 0:
                raise ValueError('slice step cannot be zero')
            
            step = 1 if position.step == None else position.step
            start = position.start
            stop = position.stop
            if start == None:
                start = -totalLength if step > 0 else -1
            if stop == None:
                stop = -1 if step > 0 else -totalLength - 1
                
            indexes = range(start, stop, step)
            if self.start == None:
                validIndexes = filter(lambda X: X + totalLength >= 0 and X < 0,
                                      indexes)
            else:
                indexes = [X + self.start for X in indexes]
                validIndexes = filter(lambda X: X > 0 and X < totalLength,
                                      indexes)
            return ''.join(self.sequence[X] for X in validIndexes)
        else:
            if self.start == None:
                # The part contains only upstream sequence
                if position + totalLength >= 0 and position < 0:
                    return self.sequence[position]
            else:
                position += self.start
                if position >= 0 and position < totalLength:
                    return self.sequence[position]
            raise IndexError
    
    def __len__(self) -> int:
        """
        Get the length of upstream sequence of the part.

        Returns
        -------
        int
            The length of the upstream sequence.
        """
        if self.start == None:
            return len(self.sequence)
        elif self.start > 0:
            return self.start
        else:
            return 0
    
    def __str__(self) -> str:
        """
        Get a string representation of the sequence.

        Returns
        -------
        str
            The sequence string.
        """
        return self.sequence
    
    def insert(self) -> str:
        """
        Get the insert sequence of the part.

        Returns
        -------
        str
            The insert sequence of the part.
        """
        return self.sequence[self.insertStart : self.insertStop]
    
    def upstream(self) -> str:
        """
        Get the upstream sequence (with respect to the start) of the part.

        Returns
        -------
        str
            The upstream sequence of the part.
        """
        if self.start == None:
            return self.sequence
        elif self.start > 0:
            return self.sequence[:self.start] + \
                   '-' * (self.start - len(self.sequence))
        else:
            return ''

    @classmethod
    def fromDict(ClassType, classData: dict):
        """
        Deserialize a dictionary to a BasePart object.

        Returns
        -------
        BasePart
            A BasePart object constructed from the given dictionary.
        """
        newObject = ClassType()
        
        if 'sequence' in classData:
            newObject.sequence = classData['sequence']
        if 'start' in classData:
            newObject.start = classData['start']
        
        return newObject
    
    def toDict(self) -> dict:
        """
        Serialize the object to a dictionary.

        Returns
        -------
        str
            A dictionary containing the class data.
        """
        return self.__dict__
    
    def replace(self, sequence: str, start = 0, stop = None):
        """
        Replace a specific region of the part with a given sequence.

        Parameters
        ----------
        sequence : str
            A sequence string to replace the original sequence of the part.
        start : int, optional
            An integer indicating the start position of the region to replace. 
            The default is 0.
        stop : int or NoneType, optional
            An integer indicating the stop position of the region to replace, 
            or None if the whole part should be replaced. 
            The default is None.

        Returns
        -------
        None.
        """
        if stop == None:
            stop = len(self.sequence)
        if self.start is not None and self.start >= stop:
            self.start += len(sequence) + start - stop
        self.sequence = self.sequence[:start] + sequence + self.sequence[stop:]
    
    @staticmethod
    def regularizeSequence(sequence: str) -> str:
        """
        Regularize a sequence string with following operations:
            - Remove white spaces
            - Capitalize all characters 

        Parameters
        ----------
        sequence : str
            A sequence string.

        Returns
        -------
        str
            The regularized sequence string.
        """
        return ''.join(X.upper() if X not in ' \t\n\r\v\f' else '' 
                       for X in sequence)
