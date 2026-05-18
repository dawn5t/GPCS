#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun May 17 18:38:21 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class FileEncodingUnknownException(Exception):
    def __init__(self, filename: str, failedEncodings: list[str]):
        self.filename = filename
        self.failedEncodings = failedEncodings
    
    def __str__(self) -> str:
        return 'The file "{}" cannot be parsed with following encodings: {}.'.\
               format(self.filename, ','.join(self.failedEncodings))
