#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:57:43 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.config.Reference import BaseReferenceConfig
from infrastructure.reference.ReferenceResolver import \
    BaseReferenceResolver, DatabaseReferenceResolver
from infrastructure.reference.Reference import \
    BaseReference, LinkReference, InternalReference, DatabaseReference


class TestBaseReferenceResolver(unittest.TestCase):
    """
    The test cases for BaseReferenceResolver.
    """
    def setUp(self):
        """Set up default config."""
        self.config = BaseReferenceConfig()
    
    def test_init_with_config(self):
        """Test initialization with custom config."""
        resolver = BaseReferenceResolver(self.config)
        
        self.assertEqual(resolver.config, self.config)
    
    def test_init_default_config(self):
        """Test initialization uses default config."""
        resolver = BaseReferenceResolver()
        
        self.assertIsNotNone(resolver.config)
        self.assertIsInstance(resolver.config, BaseReferenceConfig)
    
    def test_resolveURL_link_reference(self):
        """Test resolving LinkReference returns URL."""
        link_ref = LinkReference('page.html', 'http://example.com/section/')
        resolver = BaseReferenceResolver()
        
        result = resolver.resolveURL(link_ref)
        
        self.assertEqual(result, 'http://example.com/section/page.html')
    
    def test_resolveURL_base_reference(self):
        """Test resolving BaseReference returns empty string."""
        ref = BaseReference('ID123', 'ns')
        resolver = BaseReferenceResolver()
        
        result = resolver.resolveURL(ref)
        
        self.assertEqual(result, '')
    
    def test_resolveURL_internal_reference_no_config(self):
        """Test resolving InternalReference without config returns empty."""
        ref = InternalReference('CTX001', 'context')
        resolver = BaseReferenceResolver()
        
        result = resolver.resolveURL(ref)
        
        self.assertEqual(result, '')

class TestDatabaseReferenceResolver(unittest.TestCase):
    """
    The test cases for DatabaseReferenceResolver.
    """
    def setUp(self):
        """Set up config with base URLs."""
        self.config = BaseReferenceConfig(baseUrlMap={
            'self': 'http://localhost/api',
            'PDB': 'https://rcsb.org/entry',
            'UniProt': 'https://uniprot.org/uniprot'
        })
    
    def test_init(self):
        """Test initialization."""
        resolver = DatabaseReferenceResolver(self.config)
        
        self.assertEqual(resolver.resolverType, 'string')
        self.assertEqual(resolver.config, self.config)
    
    def test_init_default_config(self):
        """Test initialization with default config."""
        resolver = DatabaseReferenceResolver()
        
        self.assertIsNotNone(resolver.config)
    
    def test_resolveURL_internal_reference_with_self(self):
        """Test resolving InternalReference with 'self' in baseUrlMap."""
        ref = InternalReference('CTX001', 'context')
        resolver = DatabaseReferenceResolver(self.config)
        
        result = resolver.resolveURL(ref)
        
        self.assertEqual(result, 'http://localhost/api/context/CTX001')
    
    def test_resolveURL_database_reference_with_config(self):
        """Test resolving DatabaseReference with configured database."""
        ref = DatabaseReference('2XYZ', 'rcsb', database='PDB')
        resolver = DatabaseReferenceResolver(self.config)
        
        result = resolver.resolveURL(ref)
        
        self.assertEqual(result, 'https://rcsb.org/entry/rcsb/2XYZ')
    
    def test_resolveURL_database_reference_with_uniprot(self):
        """Test resolving UniProt database reference."""
        ref = DatabaseReference('P12345', 'swissprot', database='UniProt')
        resolver = DatabaseReferenceResolver(self.config)
        
        result = resolver.resolveURL(ref)
        
        self.assertEqual(result, 'https://uniprot.org/uniprot/swissprot/P12345')
    
    def test_resolveURL_database_reference_missing_config(self):
        """Test resolving DatabaseReference without matching config."""
        ref = DatabaseReference('ID123', 'ns', database='UnknownDB')
        resolver = DatabaseReferenceResolver(self.config)
        
        result = resolver.resolveURL(ref)
        
        # Falls back to BaseReferenceResolver, returns '' for non-LinkReference
        self.assertEqual(result, '')
    
    def test_resolveURL_link_reference_fallback(self):
        """Test that LinkReference still works through parent class."""
        link_ref = LinkReference('test.html', 'http://example.com/')
        resolver = DatabaseReferenceResolver(self.config)
        
        result = resolver.resolveURL(link_ref)
        
        # Falls back to BaseReferenceResolver which handles LinkReference
        self.assertEqual(result, 'http://example.com/test.html')
    
    def test_resolveURL_base_reference_fallback(self):
        """Test that BaseReference falls through correctly."""
        ref = BaseReference('ID999', 'ns')
        resolver = DatabaseReferenceResolver(self.config)
        
        result = resolver.resolveURL(ref)
        
        self.assertEqual(result, '')


if __name__ == '__main__':
    unittest.main()
