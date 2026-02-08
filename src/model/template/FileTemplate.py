#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Feb  6 20:18:39 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.localization.Lookup import LookupTranslation
from .Metadata import MetadataList
from .Template import BaseTemplate


class TemplateFile:
    """
    The container class for the information of template files.
    """
    def __init__(self, name: str, suffix: str = '', size: int = 0, 
                 description: str = '', staticPath: str = '', 
                 translation: LookupTranslation = None):
        """
        Initialize a TemplateFile object.

        Parameters
        ----------
        name : str
            A string representing the name of the template file (suffix not 
            included).
        suffix : str, optional
            A string representing the suffix of the template file.
            The default is an empty string, i.e. no suffix.
        size : int, optional
            An integer indicating the size of the file in bytes.
            The default is 0.
        description : str, optional
            A string representing the description of the template file.
            The default is an empty string.
        staticPath : str, optional
            A string representing the path to the template file.
            The default is an empty string.
        translation : LookupTranslation or None, optional
            A LookupTranslation object used to localize the description of 
            the template file, or NoneType if no translation.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.suffix = suffix
        self.size = size
        self.description = description
        self.staticPath = staticPath
        self.translation = translation
    
    def localizedDescription(self) -> str:
        """
        Get translated description about the file.

        Returns
        -------
        str
            A string representing the translated description.
        """
        if self.translation:
            return self.translation.translate(self.description)
        return self.description

class FileTemplate(BaseTemplate):
    """
    The base class for file templates.
    """
    def __init__(self, ID: int, name: str, templateType: str, 
                 files: list[TemplateFile], subtype: str = '', 
                 description: str = '', metadata: MetadataList = None, 
                 multipleFiles: bool = False):
        """
        Initialize a FileTemplate object.

        Parameters
        ----------
        ID : int
            The identity of the template.
        name : str
            A string representing the name of the template.
        templateType : str
            A string representing the type of the template.
        files : list[TemplateFile]
            A list of TemplateFile objects holding the information about 
            a combination of files associated with the template.
        subtype : str, optional
            A string representing the subtype of the template.
            The default is an empty string.
        description : str, optional
            A string representing the description of the template.
            The default is an empty string.
        metadata : MetadataList or NoneType, optional
            A MetadataList object holding the meta-data about the associated 
            files, or None if no meta-data is available.
            The default is None.
        translation : TemplateTranslation or NoneType, optional
            A TemplateTranslation object used to translate the displayed 
            information about the file, or None if the original description 
            shall be used.
            The default is None.
        multipleFiles : bool, optional
            Whether items in **files** can be duplicated to allow registering 
            one or multiple files of a same file format.
            The default is False.

        Returns
        -------
        None.
        """
        super().__init__(ID, name, templateType, subtype, description, 
                         metadata)
        self.files = files
        self.multipleFiles = multipleFiles
