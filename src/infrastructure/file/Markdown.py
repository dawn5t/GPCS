#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 11:42:01 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class MarkdownSection:
    """
    The container class for sections in a markdown file.
    """
    def __init__(self, title: str = '', content: str = '', 
                 subsections: list['MarkdownSection'] = None):
        """
        Initialize a MarkdownSection object.

        Parameters
        ----------
        title: str, optional
            The title of the section.
            The default is an empty string.
        content : str, optional
            The text directly associated with the section.
            The default is an empty string.
        subsections : list[MarkdownSection] or NoneType, optional
            A list of MarkdownSection objects representing the subsections 
            included in this section, or None if no subsections.
            The default is None.

        Returns
        -------
        None.
        """
        self.title = title
        self.content = content
        self.subsections = subsections

class MarkdownFile:
    """
    The base class for parsing markdown files.
    """
    def __init__(self, filename: str):
        """
        Initialize a MarkdownFile object.

        Parameters
        ----------
        filename : str
            The name of the markdown file.

        Returns
        -------
        None.
        """
        self.filename = filename
    
    @staticmethod
    def getLevelFromTitleLine(line: str) -> int:
        length = len(line)
        start = 0
        while start < length:
            character = line[start]
            if character == '#':
                break
            if character not in ' \t':
                return None
            start += 1
        if start == length:
            return None
        
        stop = start + 1
        while stop < length and line[stop] == '#':
            stop += 1
        return stop - start - 1
    
    @staticmethod
    def parseSubsections(file: object, currentLevel: int = None) \
                        -> list[MarkdownSection]:
        sections = []
        title = ''
        content = ''
        subsections = []
        while True:
            lineStart = file.tell()
            line = file.readline()
            if len(line) == 0:
                break
            
            level = MarkdownFile.getLevelFromTitleLine(line)
            if level is None:
                if currentLevel is not None:
                    # Parse the section content
                    content += line
            else:
                if currentLevel is None:
                    currentLevel = level
                if level == currentLevel:
                    # Beginning of a new section
                    if len(title) > 0 or len(content) > 0 or \
                       len(subsections) > 0:
                        # Save the previous section if it is not empty
                        sections.append(MarkdownSection(title, content, 
                                                        subsections))
                    
                    # Parse the section title
                    index = line.index('#' * (currentLevel + 1)) + \
                            currentLevel + 1
                    title = line[index:].strip()
                    content = ''
                    subsections = []
                elif level > currentLevel:
                    # Beginning of a subsection
                    file.seek(lineStart)
                    subsections += MarkdownFile.parseSubsections(file, level)
                else:
                    # End of the section
                    file.seek(lineStart)
                    break
        
        # Save the previous section if it is not empty
        sections.append(MarkdownSection(title, content, subsections))
        
        return sections
    
    def parseSections(self) -> list[MarkdownSection]:
        """
        Parse the file as a list of section.

        Returns
        -------
        list[MarkdownSection]
            A list of MarkdownSection object holding the file content divided 
            by section titles.
        """
        sections = []
        with open(self.filename, 'r') as dataFile:
            sections = self.parseSubsections(dataFile)
        return sections
