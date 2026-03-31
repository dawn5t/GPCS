#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:53:44 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.Reference import \
    DatabaseReference, DOIReferenece, InternalReference, LinkReference


class TestDatabaseReference(unittest.TestCase):
    """
    The test cases for DatabaseReference.
    """
    def test_init(self):
        """Test initialization with all parameters."""
        ref = DatabaseReference('NP_123456', 'NCBI', 'database', 'Protein')
        
        self.assertEqual(ref.ID, 'NP_123456')
        self.assertEqual(ref.namespace, 'NCBI')
        self.assertEqual(ref.referenceType, 'database')
        self.assertEqual(ref.database, 'Protein')
    
    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        ref = DatabaseReference('ABC123')
        
        self.assertEqual(ref.ID, 'ABC123')
        self.assertEqual(ref.namespace, '')
        self.assertEqual(ref.referenceType, 'database')
        self.assertEqual(ref.database, '')
    
    def test_to_dict(self):
        """Test serialization to dictionary."""
        ref = DatabaseReference('NM_789012','GenBank','database','Nucleotide')
        
        result = ref.toDict()
        
        self.assertEqual(result['ID'], 'NM_789012')
        self.assertEqual(result['namespace'], 'GenBank')
        self.assertEqual(result['referenceType'], 'database')
        self.assertEqual(result['database'], 'Nucleotide')
    
    def test_from_dict(self):
        """Test deserialization from dictionary."""
        data = {'ID': 'Q9ABC1', 'namespace': 'UniProt', 
                'referenceType': 'database', 'database': 'Swiss-Prot'}
        
        result = DatabaseReference.fromDict(data)
        
        self.assertEqual(result.ID, 'Q9ABC1')
        self.assertEqual(result.namespace, 'UniProt')
        self.assertEqual(result.referenceType, 'database')
        self.assertEqual(result.database, 'Swiss-Prot')
    
    def test_to_json(self):
        """Test serialization to JSON string."""
        ref = DatabaseReference('P12345', 'RefSeq')
        
        result = ref.toJSON()
        
        self.assertIn("P12345", result)
        self.assertIn("RefSeq", result)
    
    def test_from_json(self):
        """Test deserialization from JSON string."""
        jsonData = '{"ID": "X67890", "namespace": "Ensembl", ' \
                   '"referenceType": "database", "database": "Human"}'
        
        result = DatabaseReference.fromJSON(jsonData)
        
        self.assertEqual(result.ID, 'X67890')
        self.assertEqual(result.namespace, 'Ensembl')
        self.assertEqual(result.database, 'Human')
    
    def test_equality(self):
        """Test equality comparison."""
        ref1 = DatabaseReference('ID1', 'DB', 'database', 'Type1')
        ref2 = DatabaseReference('ID1', 'DB', 'database', 'Type1')
        
        self.assertEqual(ref1, ref2)
    
    def test_inequality_different_ID(self):
        """Test inequality with different ID."""
        ref1 = DatabaseReference('ID1', 'DB', 'database', 'Type1')
        ref2 = DatabaseReference('ID2', 'DB', 'database', 'Type1')
        
        self.assertNotEqual(ref1, ref2)
    
    def test_inequality_different_database(self):
        """Test inequality with different database type."""
        ref1 = DatabaseReference('ID1', 'DB', 'database', 'Type1')
        ref2 = DatabaseReference('ID1', 'DB', 'database', 'Type2')
        
        self.assertNotEqual(ref1, ref2)

class TestDOIReferenece(unittest.TestCase):
    """
    The test cases for DOIReference.
    """
    def test_init(self):
        """Test initialization with all parameters."""
        ref = DOIReferenece('10.1038/s41586-023', '', 'DOI')
        
        self.assertEqual(ref.ID, '10.1038/s41586-023')
        self.assertEqual(ref.referenceType, 'DOI')
    
    def test_get_organizer(self):
        """Test extracting organizer code from namespace."""
        ref = DOIReferenece('article-123', 'doi.org/10.1234')
        
        result = ref.getOrganizer()
        
        self.assertEqual(result, 'org/10.1234')
    
    def test_get_url(self):
        """Test generating URL from DOI."""
        ref = DOIReferenece('abc-456', 'doi')
        
        result = ref.getURL()
        
        self.assertEqual(result, 'https://doi.org/doi/abc-456')
    
    def test_to_dict(self):
        """Test serialization to dictionary."""
        ref = DOIReferenece('10.1000/x', 'journal')
        
        result = ref.toDict()
        
        self.assertEqual(result['ID'], '10.1000/x')
        self.assertEqual(result['referenceType'], 'DOI')

class TestInternalReference(unittest.TestCase):
    """
    The test cases for InternalReference.
    """
    def test_init(self):
        """Test initialization with all parameters."""
        ref = InternalReference('INT_001', 'internal_ns', 'internal')
        
        self.assertEqual(ref.ID, 'INT_001')
        self.assertEqual(ref.namespace, 'internal_ns')
        self.assertEqual(ref.referenceType, 'internal')
    
    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        ref = InternalReference('ITEM-42')
        
        self.assertEqual(ref.ID, 'ITEM-42')
        self.assertEqual(ref.namespace, '')
        self.assertEqual(ref.referenceType, 'internal')
    
    def test_to_dict(self):
        """Test serialization to dictionary."""
        ref = InternalReference('GENE_789', 'genome')
        
        result = ref.toDict()
        
        self.assertEqual(result['ID'], 'GENE_789')
        self.assertEqual(result['namespace'], 'genome')
    
    def test_from_dict(self):
        """Test deserialization from dictionary."""
        data = {'ID': 'PROTEIN_X', 'namespace': 'proteome', 
                'referenceType': 'internal'}
        
        result = InternalReference.fromDict(data)
        
        self.assertEqual(result.ID, 'PROTEIN_X')
        self.assertEqual(result.namespace, 'proteome')

class TestLinkReference(unittest.TestCase):
    """
    The test cases for LinkReference.
    """
    def test_init(self):
        """Test initialization with all parameters."""
        ref = LinkReference('page.html', 'http://example.com/', 'link')
        
        self.assertEqual(ref.ID, 'page.html')
        self.assertEqual(ref.namespace, 'http://example.com/')
        self.assertEqual(ref.referenceType, 'link')
    
    def test_get_namespace(self):
        """Test extracting namespace from URL."""
        ref = LinkReference('file.txt', 'https://www.example.com/path/')
        
        result = ref.getNamespace()
        
        self.assertEqual(result, 'www.example.com/path')
    
    def test_get_namespace_with_trailing_slashes(self):
        """Test extracting namespace with trailing slashes."""
        ref = LinkReference('', 'http://example.com///')
        
        result = ref.getNamespace()
        
        self.assertEqual(result, 'example.com')
    
    def test_get_url(self):
        """Test generating URL from namespace and ID."""
        ref = LinkReference('search.php', 'https://google.com/')
        
        result = ref.getURL()
        
        self.assertEqual(result, 'https://google.com/search.php')
    
    def test_to_dict(self):
        """Test serialization to dictionary."""
        ref = LinkReference('index.html', 'ftp://media.example.org/')
        
        result = ref.toDict()
        
        self.assertEqual(result['ID'], 'index.html')
        self.assertEqual(result['namespace'], 'ftp://media.example.org/')
    
    def test_from_dict(self):
        """Test deserialization from dictionary."""
        data = {'ID': 'resource.pdf', 'namespace': 'http://cdn.io/', 
                'referenceType': 'link'}
        
        result = LinkReference.fromDict(data)
        
        self.assertEqual(result.ID, 'resource.pdf')
        self.assertEqual(result.namespace, 'http://cdn.io/')


if __name__ == '__main__':
    unittest.main()
