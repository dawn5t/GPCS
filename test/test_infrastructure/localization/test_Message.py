#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:44:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.localization.Message import MessageTranslation
from infrastructure.config.Localization import BaseLocalizationConfig


class TestMessageTranslation(unittest.TestCase):
    """
    The test cases for MessageTranslation.
    """
    def setUp(self) -> None:
        self.localeDir = 'test_samples/Message'
    
    def test_getTranslator_with_valid_locale(self):
        """Test getting translator with valid locale and .mo file."""
        config = BaseLocalizationConfig(locale='en', localeDir=self.localeDir)
        translation = MessageTranslation(config)
        
        translator = translation.getTranslator()
        
        self.assertIsNotNone(translator)
        result = translator('hello')
        self.assertIsInstance(result, str)
    
    def test_translate_with_valid_source(self):
        """Test translating a source string that exists in .mo file."""
        config = BaseLocalizationConfig(locale='zh', localeDir=self.localeDir)
        translation = MessageTranslation(config)
        
        result = translation.translate('context name')
        
        self.assertEqual(result, '遗传背景名')
    
    def test_translate_nonexistent_source(self):
        """Test translating a source string that doesn't exist in .mo file."""
        config = BaseLocalizationConfig(locale='en', localeDir=self.localeDir)
        translation = MessageTranslation(config)
        
        result = translation.translate('nonexistent_string_xyz')
        
        self.assertEqual(result, 'nonexistent_string_xyz')
    
    def test_getTranslator_without_mo_file(self):
        """Test getting translator when .mo file doesn't exist."""
        config = BaseLocalizationConfig(locale='en', localeDir='nonexistent')
        translation = MessageTranslation(config)
        
        translator = translation.getTranslator()
        
        self.assertIsNotNone(translator)
        result = translator('hello')
        self.assertEqual(result, 'hello')
    
    def test_translate_without_mo_file(self):
        """Test translating when .mo file doesn't exist."""
        config = BaseLocalizationConfig(locale='en', localeDir='nonexistent')
        translation = MessageTranslation(config)
        
        result = translation.translate('hello')
        
        self.assertEqual(result, 'hello')


if __name__ == '__main__':
    unittest.main()
