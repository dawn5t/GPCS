#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:44:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.localization.Lookup import LookupTranslation
from infrastructure.config.Localization import BaseLocalizationConfig


class TestLookupTranslation(unittest.TestCase):
    """
    The test cases for LookupTranslation.
    """
    def setUp(self) -> None:
        localeMap = {
            'en': {'hello': 'Hello', 'world': 'World'},
            'zh': {'hello': '你好', 'world': '世界'}
        }
        localeConfig = BaseLocalizationConfig('en')
        self.translation = LookupTranslation(localeMap, localeConfig)
    
    def test_matchLocale_exact_match(self):
        """Test matching locale with exact match."""
        locales = ['en', 'zh', 'fr']
        
        result = LookupTranslation.matchLocale('en', locales)
        
        self.assertEqual(result, 'en')
    
    def test_matchLocale_prefix_match(self):
        """Test matching locale with prefix match."""
        locales = ['en', 'zh', 'fr']
        
        result = LookupTranslation.matchLocale('en-US', locales)
        
        self.assertEqual(result, 'en')
    
    def test_matchLocale_no_match(self):
        """Test matching locale when no match found."""
        locales = ['en', 'zh', 'fr']
        
        result = LookupTranslation.matchLocale('invalid', locales)
        
        self.assertEqual(result, '')
    
    def test_matchLocale_empty_locales_list(self):
        """Test matching locale with empty locales list."""
        locales = []
        
        result = LookupTranslation.matchLocale('en', locales)
        
        self.assertEqual(result, '')
    
    def test_getTranslator_with_matching_locale(self):
        """Test getting translator with matching locale."""
        translator = self.translation.getTranslator()
        
        result = translator('hello')
        
        self.assertEqual(result, 'Hello')
    
    def test_translate_with_matching_locale(self):
        """Test translating with matching locale."""
        self.translation.config.locale = 'zh'
        
        result = self.translation.translate('hello')
        
        self.assertEqual(result, '你好')
    
    def test_translate_undefined_key(self):
        """Test translating undefined key returns source."""
        self.translation.config.locale = 'en'
        
        result = self.translation.translate('undefined_key')
        
        self.assertEqual(result, 'undefined_key')
    
    def test_translate_undefined_locale(self):
        """Test translating with undefined locale returns source."""
        self.translation.config.locale = 'invalid_locale'
        
        result = self.translation.translate('hello')
        
        self.assertEqual(result, 'hello')


if __name__ == '__main__':
    unittest.main()
