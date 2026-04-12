#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 18:51:17 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.template.FileTemplate import FileTemplate, TemplateFile
from model.template.Metadata import MetadataList, MetadataEntry


class TestTemplateFile(unittest.TestCase):
    """
    The test cases for TemplateFile.
    """
    def _create_simple_file(self) -> TemplateFile:
        """Helper method to create a simple template file."""
        return TemplateFile('template', suffix='.txt')

    def _create_complete_file(self) -> TemplateFile:
        """Helper method to create a complete template file."""
        return TemplateFile(
            name='complete_template',
            suffix='.xml',
            size=1024,
            description='A complete XML template.',
            staticPath='/templates/complete.xml'
        )

    # Tests for TemplateFile.__init__()
    def test_initialization_with_minimum_params(self):
        """Test creating a file with minimal required parameters."""
        file = TemplateFile('simple')

        self.assertEqual(file.name, 'simple')
        self.assertEqual(file.suffix, '')
        self.assertEqual(file.size, 0)
        self.assertEqual(file.description, '')
        self.assertEqual(file.staticPath, '')
        self.assertIsNone(file.translation)

    def test_initialization_with_all_params(self):
        """Test creating a file with all parameters."""
        file = TemplateFile(
            name='full_file',
            suffix='.json',
            size=2048,
            description='JSON template file.',
            staticPath='/data/templates/full.json'
        )

        self.assertEqual(file.name, 'full_file')
        self.assertEqual(file.suffix, '.json')
        self.assertEqual(file.size, 2048)
        self.assertEqual(file.description, 'JSON template file.')
        self.assertEqual(file.staticPath, '/data/templates/full.json')
        self.assertIsNone(file.translation)

    def test_initialization_default_suffix(self):
        """Test that suffix defaults to empty string."""
        file = TemplateFile('no_suffix')

        self.assertEqual(file.suffix, '')

    def test_initialization_default_size(self):
        """Test that size defaults to 0."""
        file = TemplateFile('zero_size')

        self.assertEqual(file.size, 0)

    def test_initialization_default_description(self):
        """Test that description defaults to empty string."""
        file = TemplateFile('empty_desc')

        self.assertEqual(file.description, '')

    def test_initialization_default_static_path(self):
        """Test that staticPath defaults to empty string."""
        file = TemplateFile('no_path')

        self.assertEqual(file.staticPath, '')

    # Tests for localizedDescription()
    def test_localized_description_no_translation(self):
        """Test localized description returns original when no translation."""
        file = TemplateFile(
            name='test',
            description='Original description.'
        )

        self.assertEqual(file.localizedDescription(), 'Original description.')

    def test_localized_description_empty(self):
        """Test localized description with empty description."""
        file = TemplateFile('empty')

        self.assertEqual(file.localizedDescription(), '')

    # Tests for attribute access
    def test_name_access(self):
        """Test name attribute is accessible."""
        file = TemplateFile('my_template_file')
        self.assertEqual(file.name, 'my_template_file')

    def test_suffix_access(self):
        """Test suffix attribute is accessible."""
        file = TemplateFile('test', suffix='.py')
        self.assertEqual(file.suffix, '.py')

    def test_size_access(self):
        """Test size attribute is accessible."""
        file = TemplateFile('big_file', size=1048576)
        self.assertEqual(file.size, 1048576)

    def test_description_access(self):
        """Test description attribute is accessible."""
        file = TemplateFile(
            'desc_file',
            description='Detailed file description.'
        )
        self.assertEqual(file.description, 'Detailed file description.')

    def test_static_path_access(self):
        """Test staticPath attribute is accessible."""
        file = TemplateFile('path_file', staticPath='/absolute/path/file.xml')
        self.assertEqual(file.staticPath, '/absolute/path/file.xml')

class TestFileTemplate(unittest.TestCase):
    """
    The test cases for FileTemplate.
    """
    def _create_single_file(self) -> list[TemplateFile]:
        """Helper method to create a single template file."""
        return [TemplateFile('single', suffix='.xml')]

    def _create_multiple_files(self) -> list[TemplateFile]:
        """Helper method to create multiple template files."""
        return [
            TemplateFile('header', suffix='.h'),
            TemplateFile('source', suffix='.c'),
            TemplateFile('config', suffix='.cfg')
        ]

    def _create_metadata(self) -> MetadataList:
        """Helper method to create metadata for a file template."""
        entry = MetadataEntry('version', mandatory=False, defaultValue='1.0')
        return MetadataList([entry])

    # Tests for FileTemplate.__init__()
    def test_initialization_with_minimum_params(self):
        """Test creating a file template with minimal required parameters."""
        files = self._create_single_file()
        template = FileTemplate(1, 'Simple_File', 'SingleFile', files)

        self.assertEqual(template.ID, 1)
        self.assertEqual(template.name, 'Simple_File')
        self.assertEqual(template.templateType, 'SingleFile')
        self.assertEqual(template.subtype, '')
        self.assertEqual(template.description, '')
        self.assertEqual(len(template.files), 1)
        self.assertFalse(template.multipleFiles)
        self.assertIsInstance(template.metadata, MetadataList)
        self.assertEqual(len(template.metadata.entries), 0)

    def test_initialization_with_all_params(self):
        """Test creating a file template with all parameters."""
        files = self._create_multiple_files()
        metadata = self._create_metadata()
        template = FileTemplate(
            ID=2,
            name='Complete_File_Template',
            templateType='MultiFile',
            files=files,
            subtype='Code_Project',
            description='A complete file template with multiple files.',
            metadata=metadata,
            multipleFiles=True
        )

        self.assertEqual(template.ID, 2)
        self.assertEqual(template.name, 'Complete_File_Template')
        self.assertEqual(template.templateType, 'MultiFile')
        self.assertEqual(template.subtype, 'Code_Project')
        self.assertEqual(template.description, 
                         'A complete file template with multiple files.')
        self.assertEqual(len(template.files), 3)
        self.assertTrue(template.multipleFiles)
        self.assertEqual(len(template.metadata.entries), 1)

    def test_initialization_default_subtype(self):
        """Test that subtype defaults to empty string."""
        template = FileTemplate(3, 'Test', 'Type', [])

        self.assertEqual(template.subtype, '')

    def test_initialization_default_description(self):
        """Test that description defaults to empty string."""
        template = FileTemplate(4, 'Test', 'Type', [])

        self.assertEqual(template.description, '')

    def test_initialization_default_metadata(self):
        """Test that metadata defaults to empty MetadataList."""
        template = FileTemplate(5, 'Test', 'Type', [])

        self.assertIsInstance(template.metadata, MetadataList)
        self.assertEqual(len(template.metadata.entries), 0)

    def test_initialization_none_metadata(self):
        """Test that None metadata is converted to empty MetadataList."""
        template = FileTemplate(6, 'Test', 'Type', [], '', '', None)

        self.assertIsInstance(template.metadata, MetadataList)
        self.assertEqual(len(template.metadata.entries), 0)

    def test_initialization_default_multiple_files(self):
        """Test that multipleFiles defaults to False."""
        template = FileTemplate(7, 'Test', 'Type', [])

        self.assertFalse(template.multipleFiles)

    def test_initialization_empty_files_list(self):
        """Test creating a file template with empty files list."""
        template = FileTemplate(8, 'Empty_Files', 'EmptyType', [])

        self.assertEqual(len(template.files), 0)

    # Tests for attribute access
    def test_id_access(self):
        """Test ID attribute is accessible."""
        template = FileTemplate(999, 'Test', 'Type', [])
        self.assertEqual(template.ID, 999)

    def test_name_access(self):
        """Test name attribute is accessible."""
        template = FileTemplate(1, 'My_File_Template', 'Type', [])
        self.assertEqual(template.name, 'My_File_Template')

    def test_template_type_access(self):
        """Test templateType attribute is accessible."""
        template = FileTemplate(1, 'Test', 'DataFile_Type', [])
        self.assertEqual(template.templateType, 'DataFile_Type')

    def test_subtype_access(self):
        """Test subtype attribute is accessible."""
        template = FileTemplate(1, 'Test', 'Type', [], 'Custom_Subtype')
        self.assertEqual(template.subtype, 'Custom_Subtype')

    def test_description_access(self):
        """Test description attribute is accessible."""
        template = FileTemplate(1, 'Test', 'Type', [], '', 'File template description.')
        self.assertEqual(template.description, 'File template description.')

    def test_files_access(self):
        """Test files attribute is accessible."""
        files = self._create_multiple_files()
        template = FileTemplate(1, 'Test', 'Type', files)

        self.assertEqual(len(template.files), 3)
        self.assertEqual(template.files[0].name, 'header')
        self.assertEqual(template.files[1].name, 'source')
        self.assertEqual(template.files[2].name, 'config')

    def test_files_list_preserves_order(self):
        """Test that files list preserves order."""
        files = [
            TemplateFile('first', suffix='.1'),
            TemplateFile('second', suffix='.2'),
            TemplateFile('third', suffix='.3')
        ]
        template = FileTemplate(1, 'Test', 'Type', files)

        self.assertEqual(template.files[0].name, 'first')
        self.assertEqual(template.files[1].name, 'second')
        self.assertEqual(template.files[2].name, 'third')

    def test_multiple_files_access(self):
        """Test multipleFiles attribute is accessible."""
        template = FileTemplate(1, 'Test', 'Type', [], multipleFiles=True)
        self.assertTrue(template.multipleFiles)

    def test_metadata_access(self):
        """Test metadata attribute is accessible."""
        files = self._create_single_file()
        metadata = self._create_metadata()
        template = FileTemplate(1, 'Test', 'Type', files, '', '', metadata)

        self.assertEqual(len(template.metadata.entries), 1)
        self.assertEqual(template.metadata.entries[0].name, 'version')


if __name__ == '__main__':
    unittest.main()
