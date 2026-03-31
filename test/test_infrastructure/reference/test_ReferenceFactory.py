#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:56:48 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceFactory import BaseReferenceFactory
from infrastructure.config.Reference import BaseReferenceConfig
from infrastructure.reference.Reference import \
    BaseReference, LinkReference, DOIReferenece, InternalReference, \
    DatabaseReference


class TestBaseReferenceFactory(unittest.TestCase):
    """
    The test cases for BaseReferenceFactory.
    """
    def test_availableType(self):
        """Test getting available reference types."""
        result = BaseReferenceFactory.availableType()
        
        self.assertIn('', result)
        self.assertIn('link', result)
        self.assertIn('DOI', result)
        self.assertIn('internal', result)
        self.assertIn('database', result)
    
    def test_createFromDict_base_reference(self):
        """Test creating base reference from dict without type."""
        data = {'ID': 'ID1', 'namespace': '', 'referenceType': ''}
        
        result = BaseReferenceFactory.createFromDict(data)
        
        self.assertIsInstance(result, BaseReference)
        self.assertEqual(result.ID, 'ID1')
    
    def test_createFromDict_link_reference(self):
        """Test creating link reference from dict."""
        data = {'ID': 'page.html', 'namespace': 'http://example.com/', 
                'referenceType': 'link'}
        
        result = BaseReferenceFactory.createFromDict(data)
        
        self.assertIsInstance(result, LinkReference)
        self.assertEqual(result.ID, 'page.html')
    
    def test_createFromDict_doi_reference(self):
        """Test creating DOI reference from dict."""
        data = {'ID': 'abc-123', 'namespace': '', 'referenceType': 'DOI'}
        
        result = BaseReferenceFactory.createFromDict(data)
        
        self.assertIsInstance(result, DOIReferenece)
        self.assertEqual(result.ID, 'abc-123')
    
    def test_createFromDict_internal_reference(self):
        """Test creating internal reference from dict."""
        data = {'ID': 'gene_001', 'namespace': 'genome', 
                'referenceType': 'internal'}
        
        result = BaseReferenceFactory.createFromDict(data)
        
        self.assertIsInstance(result, InternalReference)
        self.assertEqual(result.ID, 'gene_001')
    
    def test_createFromDict_database_reference(self):
        """Test creating database reference from dict."""
        data = {'ID': 'NP_123456', 'namespace': 'NCBI', 
                'referenceType': 'database', 'database': 'Protein'}
        
        result = BaseReferenceFactory.createFromDict(data)
        
        self.assertIsInstance(result, DatabaseReference)
        self.assertEqual(result.database, 'Protein')
    
    def test_createFromNamespaceAndID_doi(self):
        """Test creating DOI reference from namespace and ID."""
        result = BaseReferenceFactory.createFromNamespaceAndID(
            'DOI', '10.1234', 'article-567')
        
        self.assertIsInstance(result, DOIReferenece)
        self.assertEqual(result.ID, 'article-567')
    
    def test_createFromNamespaceAndID_link(self):
        """Test creating link reference from namespace and ID."""
        result = BaseReferenceFactory.createFromNamespaceAndID(
            'link', 'http://example.com/', 'index.html')
        
        self.assertIsInstance(result, LinkReference)
        self.assertEqual(result.ID, 'index.html')
    
    def test_createFromNamespaceAndID_internal(self):
        """Test creating internal reference from namespace and ID."""
        result = BaseReferenceFactory.createFromNamespaceAndID(
            'internal', 'context_ns', 'CTX_001')
        
        self.assertIsInstance(result, InternalReference)
        self.assertEqual(result.ID, 'CTX_001')
    
    def test_createFromNamespaceAndID_database_with_db(self):
        """Test creating database reference with database parameter."""
        result = BaseReferenceFactory.createFromNamespaceAndID(
            'database', 'UniProt', 'P12345', database='Swiss-Prot')
        
        self.assertIsInstance(result, DatabaseReference)
        self.assertEqual(result.database, 'Swiss-Prot')
    
    def test_createFromNamespaceAndID_unknown_type(self):
        """Test creating reference with unknown type."""
        result = BaseReferenceFactory.createFromNamespaceAndID(
            'unknown', 'ns', 'ID123')
        
        self.assertIsInstance(result, BaseReference)
        self.assertEqual(result.referenceType, 'unknown')
    
    def test_createFromString_doi(self):
        """Test creating DOI reference from string."""
        result = BaseReferenceFactory.createFromString('10.1038/nature12345')
        
        self.assertIsInstance(result, DOIReferenece)
        self.assertEqual(result.ID, 'nature12345')
    
    def test_createFromString_invalid_no_config(self):
        """Test creating invalid reference from string without config."""
        result = BaseReferenceFactory.createFromString('invalid-format')
        
        self.assertIsNone(result)
    
    def test_createFromString_database_with_config(self):
        """Test creating database reference from string with config."""
        config = BaseReferenceConfig(baseUrlMap = {'PDB': 'https://rcsb.org'})
        
        result = BaseReferenceFactory.createFromString('PDB:rcsb:2XYZ', 
                                                       config = config)
        
        self.assertIsInstance(result, DatabaseReference)
        self.assertEqual(result.ID, '2XYZ')


if __name__ == '__main__':
    unittest.main()
