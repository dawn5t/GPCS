#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Feb  6 20:27:06 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""


class TemplateNotFoundException(Exception):
    def __init__(self, templateID: int):
        self.templateID = templateID
    
    def __str__(self) -> str:
        return 'The template of ID {} was not found in the database.'.\
               format(self.templateID)
