#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 20:57:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceParser import \
    StringReferenceParser, DoiReferenceParser, \
    InternalReferenceParser, DatabaseReferenceParser
from infrastructure.reference.Reference import \
    BaseReference, DOIReferenece, DatabaseReference, InternalReference
from infrastructure.reference.ReferenceException import \
    ReferenceTypeUnknownException


class TestStringReferenceParser(unittest.TestCase):
    """The test cases for StringReferenceParser."""
    
    def test_init_defaults(self):
        """Test initialization with defaults."""
        parser = StringReferenceParser()
        
        self.assertEqual(parser.namespace, '')
        self.assertEqual(parser.referenceType, '')
    
    def test_init_with_params(self):
        """Test initialization with custom parameters."""
        parser = StringReferenceParser('custom_ns', 'custom_type')
        
        self.assertEqual(parser.namespace, 'custom_ns')
        self.assertEqual(parser.referenceType, 'custom_type')
    
    def test_parse_simple_string(self):
        """Test parsing a simple string."""
        parser = StringReferenceParser()
        
        result = parser.parse('ID123')
        
        self.assertIsInstance(result, BaseReference)
        self.assertEqual(result.ID, 'ID123')
        self.assertEqual(result.namespace, '')
        self.assertEqual(result.referenceType, '')
    
    def test_parse_with_namespace(self):
        """Test parsing with custom namespace."""
        parser = StringReferenceParser('my_ns', 'my_type')
        
        result = parser.parse('ITEM_001')
        
        self.assertEqual(result.namespace, 'my_ns')
        self.assertEqual(result.referenceType, 'my_type')
    
    def test_parse_empty_string(self):
        """Test parsing empty string raises exception."""
        parser = StringReferenceParser()
        
        with self.assertRaises(ReferenceTypeUnknownException):
            parser.parse('')


class TestDoiReferenceParser(unittest.TestCase):
    """The test cases for DoiReferenceParser."""
    
    def test_init(self):
        """Test initialization sets correct reference type."""
        parser = DoiReferenceParser()
        
        self.assertEqual(parser.referenceType, 'DOI')
    
    def test_parse_valid_doi(self):
        """Test parsing a valid DOI string."""
        result = DoiReferenceParser.parse('10.1234/journal.article5678')
        
        self.assertIsInstance(result, DOIReferenece)
        self.assertEqual(result.ID, 'journal.article5678')
        self.assertEqual(result.namespace, '10.1234')
    
    def test_parse_valid_doi_short(self):
        """Test parsing a short valid DOI."""
        result = DoiReferenceParser.parse('10.1000/a')
        
        self.assertEqual(result.ID, 'a')
        self.assertEqual(result.namespace, '10.1000')
    
    def test_parse_invalid_no_prefix(self):
        """Test parsing DOI without 10. prefix raises exception."""
        with self.assertRaises(ReferenceTypeUnknownException):
            DoiReferenceParser.parse('99.1234/article')
    
    def test_parse_invalid_no_slash(self):
        """Test parsing DOI without slash raises exception."""
        with self.assertRaises(ReferenceTypeUnknownException):
            DoiReferenceParser.parse('10.1234')
    
    def test_parse_invalid_trailing_slash(self):
        """Test parsing DOI with trailing slash raises exception."""
        with self.assertRaises(ReferenceTypeUnknownException):
            DoiReferenceParser.parse('10.1234/')


class TestInternalReferenceParser(unittest.TestCase):
    """The test cases for InternalReferenceParser."""
    
    def test_init(self):
        """Test initialization sets correct reference type."""
        parser = InternalReferenceParser()
        
        self.assertEqual(parser.referenceType, 'internal')
    
    def test_available_namespaces(self):
        """Test that available namespaces are defined."""
        availableNamespaces = InternalReferenceParser.availableNamespaces
        self.assertIn('calibration', availableNamespaces)
        self.assertIn('context', availableNamespaces)
        self.assertIn('experiment', availableNamespaces)
        self.assertIn('method', availableNamespaces)
        self.assertIn('part', availableNamespaces)
    
    def test_parse_valid_context(self):
        """Test parsing valid context reference."""
        result = InternalReferenceParser.parse('context:CTX001')
        
        self.assertIsNotNone(result)
    
    def test_parse_valid_experiment(self):
        """Test parsing valid experiment reference."""
        result = InternalReferenceParser.parse('experiment:EXP002')
        
        self.assertIsNotNone(result)
    
    def test_parse_invalid_no_colon(self):
        """Test parsing string without colon raises exception."""
        with self.assertRaises(ReferenceTypeUnknownException):
            InternalReferenceParser.parse('INVALID_ID')
    
    def test_parse_invalid_namespace(self):
        """Test parsing unknown namespace raises exception."""
        with self.assertRaises(ReferenceTypeUnknownException):
            InternalReferenceParser.parse('unknown:ID123')        

class TestDatabaseReferenceParser(unittest.TestCase):
    """The test cases for DatabaseReferenceParser."""
    
    def test_init_no_supported_dbs(self):
        """Test initialization with no supported databases."""
        parser = DatabaseReferenceParser()
        
        self.assertEqual(parser.supportedDatabases, [])
        self.assertEqual(parser.referenceType, 'database')
    
    def test_init_with_supported_dbs(self):
        """Test initialization with supported databases."""
        dbs = ['PDB', 'UniProt', 'RefSeq']
        parser = DatabaseReferenceParser(dbs)
        
        self.assertEqual(parser.supportedDatabases, dbs)
    
    def test_parse_valid_database_reference(self):
        """Test parsing valid database reference."""
        parser = DatabaseReferenceParser(['PDB'])
        
        result = parser.parse('PDB:rcsb:2XYZ')
        
        self.assertIsInstance(result, DatabaseReference)
        self.assertEqual(result.ID, '2XYZ')
        self.assertEqual(result.namespace, 'rcsb')
        self.assertEqual(result.database, 'PDB')
    
    def test_parse_multiple_id_parts(self):
        """Test parsing database reference with multi-part ID."""
        parser = DatabaseReferenceParser(['UniProt'])
        
        result = parser.parse('UniProt:swissprot:P12345')
        
        self.assertEqual(result.ID, 'P12345')
    
    def test_parse_invalid_no_colon(self):
        """Test parsing string without colon raises exception."""
        parser = DatabaseReferenceParser(['PDB'])
        
        with self.assertRaises(ReferenceTypeUnknownException):
            parser.parse('INVALID_ID')
    
    def test_parse_too_small_id_part(self):
        """Test parsing ID with too few parts raises exception."""
        parser = DatabaseReferenceParser(['PDB'])
        
        # Needs at least 3 parts after split by ':' - database, namespace, id
        with self.assertRaises(ReferenceTypeUnknownException):
            parser.parse('PDB:rcsb')
    
    def test_parse_unsupported_database(self):
        """Test parsing unsupported database raises exception."""
        parser = DatabaseReferenceParser(['PDB'])
        
        # Even with 3 parts, if database is not supported, it fails
        with self.assertRaises(ReferenceTypeUnknownException):
            parser.parse('UNKNOWN:ns:ID123')


if __name__ == '__main__':
    unittest.main()
