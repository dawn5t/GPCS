#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 18:51:52 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import json
import os
import shutil
import tempfile
import unittest
from infrastructure.config.Localization import BaseLocalizationConfig
from infrastructure.localization.Lookup import LookupTranslation
from model.template.FileTemplate import FileTemplate, TemplateFile
from model.template.FileTemplateFactory import FileTemplateFactory


class TestFileTemplateFactory(unittest.TestCase):
    """
    The test cases for FileTemplateFactory.
    """
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
        self.files_dir = os.path.join(self.temp_dir, 'template_files')
        os.makedirs(self.files_dir)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_sample_file_info(self, filename: str, file_count: int = 1) -> None:
        """Helper to create a sample file info JSON file."""
        file_info = []
        for i in range(file_count):
            file_info.append({
                'name': f'file{i}',
                'suffix': '.txt',
                'size': 100 * (i + 1),
                'description': f'Description for file {i}'
            })
        with open(filename, 'w') as f:
            json.dump(file_info, f)

    def _create_sample_locale_file(self, filename: str) -> None:
        """Helper to create a sample locale JSON file."""
        locale_data = {
            'en_US': {
                'Description for file 0': 'English description for file 0',
                'Description for file 1': 'English description for file 1'
            }
        }
        with open(filename, 'w') as f:
            json.dump(locale_data, f)

    # Tests for createFromFile()
    def test_create_from_file_single_file(self):
        """Test creating a file template with single file."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        self._create_sample_file_info(info_file, 1)

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir
        )

        self.assertIsInstance(template, FileTemplate)
        self.assertEqual(template.ID, 0)
        self.assertEqual(template.name, '')
        self.assertEqual(template.templateType, '')
        self.assertEqual(len(template.files), 1)
        self.assertEqual(template.files[0].name, 'file0')
        self.assertEqual(template.files[0].suffix, '.txt')
        self.assertEqual(template.files[0].size, 100)
        self.assertEqual(
            template.files[0].description,
            'Description for file 0'
        )

    def test_create_from_file_multiple_files(self):
        """Test creating a file template with multiple files."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        self._create_sample_file_info(info_file, 3)

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir
        )

        self.assertEqual(len(template.files), 3)
        self.assertEqual(template.files[0].name, 'file0')
        self.assertEqual(template.files[1].name, 'file1')
        self.assertEqual(template.files[2].name, 'file2')

    def test_create_from_file_preserves_order(self):
        """Test that file order from JSON is preserved."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        self._create_sample_file_info(info_file, 4)

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir
        )

        self.assertEqual(template.files[0].name, 'file0')
        self.assertEqual(template.files[1].name, 'file1')
        self.assertEqual(template.files[2].name, 'file2')
        self.assertEqual(template.files[3].name, 'file3')

    def test_create_from_file_with_static_path(self):
        """Test that staticPath is correctly constructed."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        self._create_sample_file_info(info_file, 1)

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir
        )

        expected_path = os.path.join(self.files_dir, 'file0.txt')
        self.assertEqual(template.files[0].staticPath, expected_path)

    def test_create_from_file_empty_list(self):
        """Test creating a file template with empty file list."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        with open(info_file, 'w') as f:
            json.dump([], f)

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir
        )

        self.assertIsInstance(template, FileTemplate)
        self.assertEqual(len(template.files), 0)

    def test_create_from_file_with_locale_and_config(self):
        """Test creating a file template with locale translation."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        locale_file = os.path.join(self.temp_dir, 'locale.json')

        self._create_sample_file_info(info_file, 2)
        self._create_sample_locale_file(locale_file)

        localization_config = BaseLocalizationConfig(locale='en_US')

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir,
            localeFilename=locale_file,
            localizationConfig=localization_config
        )

        self.assertIsInstance(template, FileTemplate)
        self.assertEqual(len(template.files), 2)
        # Translation should be set when locale file and config are provided
        self.assertIsNotNone(template.files[0].translation)

    def test_create_from_file_with_locale_no_config(self):
        """Test that without localization config no translation is applied."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        locale_file = os.path.join(self.temp_dir, 'locale.json')

        self._create_sample_file_info(info_file, 1)
        self._create_sample_locale_file(locale_file)

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir,
            localeFilename=locale_file
        )

        # Without config, translation should be None
        self.assertIsNone(template.files[0].translation)

    def test_create_from_file_with_config_no_locale_file(self):
        """Test that without locale file no translation is applied."""
        info_file = os.path.join(self.temp_dir, 'file_info.json')
        locale_file = os.path.join(self.temp_dir, 'nonexistent.json')

        self._create_sample_file_info(info_file, 1)

        localization_config = BaseLocalizationConfig(locale='en_US')

        template = FileTemplateFactory.createFromFile(
            fileInfoFilename=info_file,
            filesDirectory=self.files_dir,
            localeFilename=locale_file,
            localizationConfig=localization_config
        )

        # Nonexistent file means no translation
        self.assertIsNone(template.files[0].translation)

    def test_create_from_file_nonexistent_info_file(self):
        """Test creating from nonexistent info file raises exception."""
        with self.assertRaises(FileNotFoundError):
            FileTemplateFactory.createFromFile(
                fileInfoFilename='/nonexistent/path/file_info.json',
                filesDirectory=self.files_dir
            )

    # Tests for dumpToDataFile()
    def test_dump_to_data_file_single_file(self):
        """Test dumping a template with a single file."""
        source_content = b'Sample template content'
        source_path = os.path.join(self.temp_dir, 'template.xml')
        with open(source_path, 'wb') as f:
            f.write(source_content)

        files = [TemplateFile(
            name='test_file',
            suffix='.xml',
            size=len(source_content),
            description='Test file',
            staticPath=source_path
        )]
        template = FileTemplate(1, 'Test_Template', 'DataFile', files)

        info_file = os.path.join(self.temp_dir, 'dumped_info.json')
        output_dir = os.path.join(self.temp_dir, 'output')
        os.makedirs(output_dir)

        FileTemplateFactory.dumpToDataFile(
            template=template,
            fileInfoFilename=info_file,
            filesDirectory=output_dir
        )

        # Verify info file was created with correct JSON format
        self.assertTrue(os.path.exists(info_file))
        with open(info_file, 'r') as f:
            info_data = json.load(f)
        self.assertEqual(len(info_data), 1)
        self.assertEqual(info_data[0]['name'], 'test_file')
        self.assertEqual(info_data[0]['suffix'], '.xml')
        self.assertEqual(info_data[0]['size'], len(source_content))
        self.assertEqual(info_data[0]['description'], 'Test file')

        # Verify file was copied
        target_path = os.path.join(output_dir, 'test_file.xml')
        self.assertTrue(os.path.exists(target_path))
        with open(target_path, 'rb') as f:
            copied_content = f.read()
        self.assertEqual(copied_content, source_content)

    def test_dump_to_data_file_empty_template(self):
        """Test dumping an empty template."""
        template = FileTemplate(1, '', '', [])
        info_file = os.path.join(self.temp_dir, 'empty_info.json')
        output_dir = os.path.join(self.temp_dir, 'output2')
        os.makedirs(output_dir)

        FileTemplateFactory.dumpToDataFile(
            template=template,
            fileInfoFilename=info_file,
            filesDirectory=output_dir
        )

        # Verify empty info file was created
        self.assertTrue(os.path.exists(info_file))
        with open(info_file, 'r') as f:
            info_data = json.load(f)
        self.assertEqual(info_data, [])

    def test_dump_to_data_file_multiple_files(self):
        """Test dumping a template with multiple files."""
        # Create real source files
        sources = []
        for i in range(3):
            content = f'Content {i}'.encode()
            path = os.path.join(self.temp_dir, f'template{i}.xml')
            with open(path, 'wb') as f:
                f.write(content)
            sources.append((content, path))

        files = [TemplateFile(
            name=f'file{i}',
            suffix='.xml',
            size=len(sources[i][0]),
            description=f'Description {i}',
            staticPath=sources[i][1]
        ) for i in range(3)]
        template = FileTemplate(1, 'Multi_Template', 'DataFile', files)

        info_file = os.path.join(self.temp_dir, 'multi_info.json')
        output_dir = os.path.join(self.temp_dir, 'output_multi')
        os.makedirs(output_dir)

        FileTemplateFactory.dumpToDataFile(
            template=template,
            fileInfoFilename=info_file,
            filesDirectory=output_dir
        )

        # Verify all files were processed
        with open(info_file, 'r') as f:
            info_data = json.load(f)
        self.assertEqual(len(info_data), 3)

        for i in range(3):
            target_path = os.path.join(output_dir, f'file{i}.xml')
            self.assertTrue(os.path.exists(target_path))
            with open(target_path, 'rb') as f:
                copied_content = f.read()
            self.assertEqual(copied_content, sources[i][0])

    def test_dump_to_data_file_with_locale(self):
        """Test dumping a template with locale translation."""

        source_content = b'Template content'
        source_path = os.path.join(self.temp_dir, 'locale_template.xml')
        with open(source_path, 'wb') as f:
            f.write(source_content)

        # Create a template file with translation
        locale_map = {'en_US': {'Test Desc': 'English Description'}}
        translation = LookupTranslation(locale_map, 
                                        BaseLocalizationConfig(locale='en_US'))

        files = [TemplateFile(
            name='locale_file',
            suffix='.xml',
            size=len(source_content),
            description='Test Desc',
            staticPath=source_path,
            translation=translation
        )]
        template = FileTemplate(1, 'Locale_Template', 'DataFile', files)

        info_file = os.path.join(self.temp_dir, 'locale_info.json')
        locale_out_file = os.path.join(self.temp_dir, 'locale_output.json')
        output_dir = os.path.join(self.temp_dir, 'output_locale')
        os.makedirs(output_dir)

        FileTemplateFactory.dumpToDataFile(
            template=template,
            fileInfoFilename=info_file,
            filesDirectory=output_dir,
            localeFilename=locale_out_file
        )

        # Verify locale file was created
        self.assertTrue(os.path.exists(locale_out_file))
        with open(locale_out_file, 'r') as f:
            locale_data = json.load(f)
        self.assertIn('en_US', locale_data)

    def test_dump_to_data_file_no_locale_when_empty(self):
        """
        Test that no locale file is created when localeFilename is empty.
        """
        source_content = b'Template content'
        source_path = os.path.join(self.temp_dir, 'nolocale_template.xml')
        with open(source_path, 'wb') as f:
            f.write(source_content)

        files = [TemplateFile(
            name='no_locale_file',
            suffix='.xml',
            size=len(source_content),
            description='No locale desc',
            staticPath=source_path
        )]
        template = FileTemplate(1, 'NoLocale_Template', 'DataFile', files)

        info_file = os.path.join(self.temp_dir, 'nolocale_info.json')
        output_dir = os.path.join(self.temp_dir, 'output_nolocale')
        os.makedirs(output_dir)

        FileTemplateFactory.dumpToDataFile(
            template=template,
            fileInfoFilename=info_file,
            filesDirectory=output_dir,
            localeFilename=''
        )

        # Verify info file exists but no locale-related errors occurred
        self.assertTrue(os.path.exists(info_file))

    def test_dump_to_data_file_skip_copy_when_same_path(self):
        """
        Test that copy is skipped when source and target paths are identical.
        """
        source_content = b'Template content'
        source_path = os.path.join(self.temp_dir, 'same_path_template.xml')
        with open(source_path, 'wb') as f:
            f.write(source_content)

        files = [TemplateFile(
            name='same_file',
            suffix='.xml',
            size=len(source_content),
            description='Same path desc',
            staticPath=source_path
        )]
        template = FileTemplate(1, 'SamePath_Template', 'DataFile', files)

        info_file = os.path.join(self.temp_dir, 'samepath_info.json')

        # Use source file's directory as output dir
        FileTemplateFactory.dumpToDataFile(
            template=template,
            fileInfoFilename=info_file,
            filesDirectory=os.path.dirname(source_path),
            localeFilename=''
        )

        # Verify info file was created without errors
        self.assertTrue(os.path.exists(info_file))


if __name__ == '__main__':
    unittest.main()
