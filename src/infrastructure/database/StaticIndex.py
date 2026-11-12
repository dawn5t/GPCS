#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug 17 19:36:01 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

import os


class StaticIdList:
    """
    The class of static list for identities
    """
    idFilename = 'ID.bin'
    
    def __init__(self, path: str):
        """
        Initialize a BaseStaticIndex object
        
        Parameters
        ----------
        path : str
            A string representing the path to a directory for storing 
            the static list files.

        Returns
        -------
        None.
        """
        self.filename = os.path.join(path, self.idFilename)
        if not os.path.isfile(self.filename):
            self.clear()
    
    def count(self) -> int:
        """
        Count all identities.

        Returns
        -------
        int
            Total number of identities in the list.
        """
        with open(self.filename, 'rb') as idFile:
            return int.from_bytes(idFile.read(8), 'little')
    
    def getAll(self) -> list[int]:
        """
        Get all identities.

        Returns
        -------
        list[int]
            A list of integers representing all the identities in the list.
        """
        with open(self.filename, 'rb') as idFile:
            count = int.from_bytes(idFile.read(8), 'little')
            length = int.from_bytes(idFile.read(1), 'little')
            idFile.read(7)
            IDs = idFile.read(count * length)
            return sorted(int.from_bytes(IDs[i : i + length], 'little') 
                          for i in range(0, len(IDs), length))
    
    def _length(self, ID: int) -> int:
        """
        Calculate the length for representing an identity.
        
        Parameters
        ----------
        ID : int
            The identity to represent.

        Returns
        -------
        int
            An integer representing the minimum number of bytes required for 
            representing an identity.
        """
        length = 0
        while ID > 0:
            length += 1
            ID >>= 8
        return length
    
    def index(self, ID: int) -> int | None:
        """
        Get the index of an identity in the list.

        Parameters
        ----------
        ID : int
            The identity to search.

        Returns
        -------
        int or NoneType
            An integer representing the index of the specified identity in 
            the ID list, or None if the identity does not exist.
        """
        with open(self.filename, 'rb') as idFile:
            count = int.from_bytes(idFile.read(8), 'little')
            length = int.from_bytes(idFile.read(1), 'little')
            idFile.read(7)
            i = 0
            while i < count:
                if int.from_bytes(idFile.read(length), 'little') == ID:
                    return i
                i += 1
        return None
    
    def add(self, ID: int):
        """
        Add an identity to the list.

        Parameters
        ----------
        ID : int
            The identity to add.

        Returns
        -------
        None.
        """
        with open(self.filename, 'rb+') as idFile:
            count = int.from_bytes(idFile.read(8), 'little')
            length = int.from_bytes(idFile.read(1), 'little')
            newLength = self._length(ID)
            idFile.read(7)
            if newLength <= length:
                i = 0
                while i < count:
                    if int.from_bytes(idFile.read(length), 'little') == ID:
                        return
                    i += 1
                idFile.write(ID.to_bytes(length, 'little'))
            else:
                IDs = self.getAll()
                idFile.seek(8)
                idFile.write(newLength.to_bytes(1, 'little'))
                idFile.seek(16)
                idFile.write(b''.join(X.to_bytes(newLength, 'little') 
                                      for X in IDs))
                idFile.write(ID.to_bytes(newLength, 'little'))
            idFile.seek(0)
            idFile.write((count + 1).to_bytes(8, 'little'))
    
    def clear(self):
        """
        Clear all identities.

        Returns
        -------
        None.
        """
        with open(self.filename, 'wb') as idFile:
            idFile.write((0).to_bytes(8, 'little'))
            idFile.write((1).to_bytes(1, 'little'))
            idFile.truncate(16)
        
    def delete(self, ID: int):
        """
        Delete an identity from the list.

        Parameters
        ----------
        ID : int
            The identity to delete.

        Returns
        -------
        None.
        """
        with open(self.filename, 'rb+') as idFile:
            count = int.from_bytes(idFile.read(8), 'little')
            length = int.from_bytes(idFile.read(1), 'little')
            idFile.read(7)
            i = 0
            while i < count:
                if int.from_bytes(idFile.read(length), 'little') == ID:
                    break
                i += 1
            if i == count:
                return
            
            partialContent = idFile.read()
            idFile.seek(0)
            idFile.write((count - 1).to_bytes(8, 'little'))
            idFile.seek(16 + i * length)
            idFile.write(partialContent)
            idFile.truncate()

class BaseStaticIndex:
    """
    The base class of static index for databases
    """
    metadataFilename = 'meta.tsv'
    
    def __init__(self, path: str, name = ''):
        """
        Initialize a BaseStaticIndex object
        
        Parameters
        ----------
        path : str
            A string representing the path to a directory for storing 
            the static index files.

        Returns
        -------
        None.
        """
        self.path = path
        if not os.path.exists(self.path):
            os.mkdir(self.path)
        self.idList = StaticIdList(self.path)
    
    def count(self) -> int:
        """
        Count all entries.

        Returns
        -------
        int
            Total number of indexed entries.
        """
        return self.idList.count()
    
    def IDs(self) -> list[int]:
        """
        Get a list of IDs of all entries

        Returns
        -------
        list[int]
            A list of integers representing IDs of all entries.
        """
        return self.idList.getAll()
    
    @staticmethod
    def serializePrimitive(value: object) -> str:
        """
        Serialize a primitive value into its string representation.

        Parameters
        ----------
        value : object
            The value to serialize. Supported types are None, str, int, and float.

        Returns
        -------
        str
            The string representation of the given value, suitable for storage
            in a TSV metadata field.

        Raises
        ------
        ValueError
            Raised when the value cannot be serialized.
        """
        if value is None:
            return ''
        if type(value) == str:
            return '"{}"'.format(value.replace('\\', '\\\\')
                                      .replace('"', '\\"'))
        if type(value) in (int, float):
            return str(value)
        raise ValueError('Unserializable value: {}'.format(value))
    
    @staticmethod
    def unserializePrimitive(string: str) -> object:
        """
        Unserialize a string into a primitive value.

        Parameters
        ----------
        string : str
            The string to unserialize.

        Returns
        -------
        object
            An object of type "int", "float" or "str" representing 
            the unserialized value.
        """
        if len(string) == 0:
            return None
        if string.isdecimal():
            return int(string)
        if all(X.isdecimal() or X == '.' for X in string):
            return float(string)
        return string[1 : -1].replace('\\"', '"').replace('\\\\', '\\')
    
    @staticmethod
    def serializeArray(values: list) -> str:
        """
        Serialize a list of values into a string.

        Parameters
        ----------
        values : list
            A list of values to serialize.

        Returns
        -------
        str
            A string representing the serialized array.
        """
        return '[{}]'.format(','.join(BaseStaticIndex.serializePrimitive(X)
                                                     .replace(',', '\\x2C') 
                                      for X in values))
    
    @staticmethod
    def unserializeArray(string: str) -> list:
        """
        Unserialize an array string into a list of values.

        Parameters
        ----------
        string : str
            A string to unserialize.

        Returns
        -------
        list
            A list representing the unserialized values.
        """
        return [BaseStaticIndex.unserializePrimitive(X.replace('\\x2C', ',')) 
                for X in string[1 : -1].split(',')]
    
    @staticmethod
    def serializeMetadata(metadata: dict[str, object], keys: list[str]) -> str:
        """
        Serialize a metadata dictionary into a string.

        Parameters
        ----------
        metadata : dict[str, object]
            A dictionary of strings as keys pointing to values, representing 
            the metadata to serialize.
        keys : list[str]
            A list of strings representing the ordered keys (field names) of 
            the metadata to serialize.

        Returns
        -------
        str
            A string representing the serialized metadata dictionary.
        """
        values = [BaseStaticIndex.serializePrimitive(metadata.get(X, None)) 
                  if type(metadata.get(X, None)) != list
                  else BaseStaticIndex.serializeArray(metadata.get(X, None)) 
                  for X in keys if type(X) in (int, float, str, list)]
        return '\t'.join(X.replace('\t', '\\t') for X in values)
    
    @staticmethod
    def unserializeMetadata(string: str) -> list[object]:
        """
        Unserialize a string into a list of metadata values.

        Parameters
        ----------
        string : str
            A string to unserialize.

        Returns
        -------
        list[object]
            A list of unserialized values.
        """
        values = [X.replace('\\t', '\t') for X in string.split('\t')]
        return [BaseStaticIndex.unserializeArray(X) 
                if len(X) >= 2 and X[0] == '[' and X[-1] == ']' 
                else BaseStaticIndex.unserializePrimitive(X) 
                for X in values]
    
    def metadataEntries(self) -> dict[int, dict[str, object]]:
        filename = os.path.join(self.path, self.metadataFilename)
        if not os.path.isfile(filename):
            return {}
        with open(filename, 'r') as stream:
            keys = stream.readline().rstrip('\r\n').split('\t')[1:]
            entries = {}
            for line in stream:
                identity, values = line.rstrip('\r\n').split('\t', 1)
                entries[int(identity)] = dict(zip(keys, self.unserializeMetadata(values)))
            return entries

    def metadata(self, ID: int) -> dict[str, object]:
        """
        Get the metadata of an entry.

        Parameters
        ----------
        ID : int
            The identity of an entry.

        Returns
        -------
        dict[str, object]
            A dictionary with strings as keys pointing to objects as 
            metadata values.
        """
        index = self.idList.index(ID)
        if index is None:
            return {}
        
        metadataFilename = os.path.join(self.path, self.metadataFilename)
        with open(metadataFilename, 'r') as metadataFile:
            keys = [X for X in metadataFile.readline()[:-1].split('\t')][1:]
            i = 0
            entry = metadataFile.readline()
            while i < index:
                entry = metadataFile.readline()
                i += 1
            values = self.unserializeMetadata(entry[entry.index('\t') + 1:-1])
            return dict(zip(keys, values))
    
    def metadataKeys(self) -> list[str]:
        """
        Get the keys (field names) of metadata.

        Returns
        -------
        list[str]
            A list of strings representing the key of all metadata.
        """
        metadataFilename = os.path.join(self.path, self.metadataFilename)
        if not os.path.isfile(metadataFilename):
            return []
        with open(metadataFilename, 'r+') as metadataFile:
            return metadataFile.readline()[:-1].split('\t')[1:]
    
    def add(self, ID: int, metadata: dict[str, object]):
        """
        Add an entry of given ID.

        Parameters
        ----------
        ID : int
            The ID of the entry to add.
        metadata: dict[str, object]
            A dictionary with strings as keys pointing to objects as 
            metadata values.

        Returns
        -------
        None
        """
        metadataFilename = os.path.join(self.path, self.metadataFilename)
        if not os.path.isfile(metadataFilename):
            with open(metadataFilename, 'w') as metadataFile:
                metadataFile.write('ID\n')
        
        with open(metadataFilename, 'r+') as metadataFile:
            keys = [X for X in metadataFile.readline()[:-1].split('\t')][1:]
            extraKeys = [X for X in metadata if len(X) > 0 and X not in keys]
            extraKeyCount = len(extraKeys)
            newKeys = keys + extraKeys
            entries = metadataFile.readlines()
            idString = '{}\t'.format(ID)
            newEntry = '{}{}\n'.format(idString, 
                                       self.serializeMetadata(metadata, 
                                                              newKeys))
            index = self.idList.index(ID)
            if index is None and extraKeyCount == 0:
                metadataFile.write(newEntry)
            else:
                if extraKeyCount > 0:
                    entries = [X[:-1] + '\t' * extraKeyCount + '\n' 
                               for X in entries]
                if index is None:
                    entries.append(newEntry)
                else:
                    entries[index] = newEntry
                metadataFile.seek(0)
                metadataFile.write('ID\t{}\n'.format('\t'.join(newKeys)))
                metadataFile.writelines(entries)
                metadataFile.truncate()
        self.idList.add(ID)
    
    def clear(self):
        """
        Clear all entries.

        Returns
        -------
        None.
        """
        self.idList.clear()
        metadataFilename = os.path.join(self.path, self.metadataFilename)
        with open(metadataFilename, 'w') as metadataFile:
            metadataFile.write('ID\n')
    
    def delete(self, ID: int):
        """
        Delete an entry of given ID.

        Parameters
        ----------
        ID : int
            The ID of the entry to delete.

        Returns
        -------
        None
        """
        index = self.idList.index(ID)
        if index is None:
            return
        self.idList.delete(ID)
        
        metadataFilename = os.path.join(self.path, self.metadataFilename)
        with open(metadataFilename, 'r+') as metadataFile:
            keys = metadataFile.readline()
            entries = metadataFile.readlines()
            del entries[index]
            metadataFile.seek(0)
            metadataFile.write(keys)
            metadataFile.writelines(entries)
            metadataFile.truncate()
