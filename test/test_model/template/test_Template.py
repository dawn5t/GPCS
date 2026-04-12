#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 18:50:51 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.template.Template import BaseTemplate
from model.template.Metadata import MetadataList, MetadataEntry


class TestBaseTemplate(unittest.TestCase):
    """
    The test cases for BaseTemplate.
    """
    def _create_simple_metadata(self) -> MetadataList:
        """Helper method to create simple metadata."""
        entry = MetadataEntry('sample_type', mandatory = False, 
                              defaultValue = 'unknown')
        return MetadataList([entry])

    def _create_complex_metadata(self) -> MetadataList:
        """Helper method to create complex metadata with multiple entries."""
        entries = [
            MetadataEntry('author', mandatory=True),
            MetadataEntry('date', mandatory=False, defaultValue='2026-01-01'),
            MetadataEntry('version', mandatory=False, defaultValue='1.0')
        ]
        return MetadataList(entries)

    # Tests for BaseTemplate.__init__()
    def test_initialization_with_minimum_params(self):
        """Test creating a template with minimal required parameters."""
        template = BaseTemplate(1, 'Basic_Template', 'Standard')

        self.assertEqual(template.ID, 1)
        self.assertEqual(template.name, 'Basic_Template')
        self.assertEqual(template.templateType, 'Standard')
        self.assertEqual(template.subtype, '')
        self.assertEqual(template.description, '')
        self.assertIsInstance(template.metadata, MetadataList)
        self.assertEqual(len(template.metadata.entries), 0)

    def test_initialization_with_all_params(self):
        """Test creating a template with all parameters."""
        metadata = self._create_complex_metadata()
        template = BaseTemplate(
            ID=2,
            name='Complete_Template',
            templateType='Advanced',
            subtype='SubType_A',
            description='A fully specified template.',
            metadata=metadata
        )

        self.assertEqual(template.ID, 2)
        self.assertEqual(template.name, 'Complete_Template')
        self.assertEqual(template.templateType, 'Advanced')
        self.assertEqual(template.subtype, 'SubType_A')
        self.assertEqual(template.description, 'A fully specified template.')
        self.assertEqual(template.metadata, metadata)
        self.assertEqual(len(template.metadata.entries), 3)

    def test_initialization_default_subtype(self):
        """Test that subtype defaults to empty string."""
        template = BaseTemplate(3, 'Test', 'Standard')

        self.assertEqual(template.subtype, '')

    def test_initialization_default_description(self):
        """Test that description defaults to empty string."""
        template = BaseTemplate(4, 'Test', 'Standard')

        self.assertEqual(template.description, '')

    def test_initialization_default_metadata(self):
        """Test that metadata defaults to empty MetadataList."""
        template = BaseTemplate(5, 'Test', 'Standard')

        self.assertIsInstance(template.metadata, MetadataList)
        self.assertEqual(len(template.metadata.entries), 0)

    def test_initialization_none_metadata(self):
        """Test that None metadata is converted to empty MetadataList."""
        template = BaseTemplate(6, 'Test', 'Standard', '', '', None)

        self.assertIsInstance(template.metadata, MetadataList)
        self.assertEqual(len(template.metadata.entries), 0)

    def test_initialization_empty_strings(self):
        """Test creating a template with empty strings for optional params."""
        template = BaseTemplate(7, '', 'Type', '', '')

        self.assertEqual(template.ID, 7)
        self.assertEqual(template.name, '')
        self.assertEqual(template.templateType, 'Type')
        self.assertEqual(template.subtype, '')
        self.assertEqual(template.description, '')

    def test_initialization_long_description(self):
        """Test creating a template with long description."""
        long_desc = 'This is a comprehensive template for experimental ' \
                    'protocol documentation. It includes sections for ' \
                    'materials, methods, expected outcomes, and safety notes.'
        template = BaseTemplate(8, 'Long_Desc_Template', 'Standard',
                               '', long_desc)

        self.assertEqual(template.description, long_desc)

    # Tests for attribute access
    def test_id_access(self):
        """Test ID attribute is accessible."""
        template = BaseTemplate(999, 'Test', 'Type')
        self.assertEqual(template.ID, 999)

    def test_name_access(self):
        """Test name attribute is accessible."""
        template = BaseTemplate(1, 'My_Template_Name', 'Type')
        self.assertEqual(template.name, 'My_Template_Name')

    def test_template_type_access(self):
        """Test templateType attribute is accessible."""
        template = BaseTemplate(1, 'Test', 'Experimental_Type')
        self.assertEqual(template.templateType, 'Experimental_Type')

    def test_subtype_access(self):
        """Test subtype attribute is accessible."""
        template = BaseTemplate(1, 'Test', 'Type', 'Custom_Subtype')
        self.assertEqual(template.subtype, 'Custom_Subtype')

    def test_description_access(self):
        """Test description attribute is accessible."""
        template = BaseTemplate(1, 'Test', 'Type', '', 
                                'Detailed description here.')
        self.assertEqual(template.description, 'Detailed description here.')

    def test_metadata_access(self):
        """Test metadata attribute is accessible."""
        metadata = self._create_simple_metadata()
        template = BaseTemplate(1, 'Test', 'Type', '', '', metadata)

        self.assertEqual(len(template.metadata.entries), 1)
        self.assertEqual(template.metadata.entries[0].name, 'sample_type')

    def test_metadata_modification(self):
        """Test that metadata entries can be modified."""
        metadata = self._create_simple_metadata()
        template = BaseTemplate(1, 'Test', 'Type', '', '', metadata)

        new_entry = MetadataEntry('added_field', mandatory=False)
        template.metadata.entries.append(new_entry)

        self.assertEqual(len(template.metadata.entries), 2)


if __name__ == '__main__':
    unittest.main()
