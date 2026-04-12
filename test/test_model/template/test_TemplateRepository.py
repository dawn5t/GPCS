#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Apr 11 19:31:56 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import shutil
import tempfile
import unittest
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import TemplateDB
from model.template.Template import BaseTemplate
from model.template.TemplateRepository import BaseTemplateRepository
from model.template.TemplateException import TemplateNotFoundException


class TestBaseTemplateRepository(unittest.TestCase):
    """
    The test cases for BaseTemplateRepository.
    """
    def setUp(self) -> None:
        """Create a temporary database and directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        config = BaseDatabaseConfig(self.temp_dir)
        self.database = TemplateDB(config)
        self.repository = BaseTemplateRepository(self.database)

    def tearDown(self) -> None:
        """Clean up temporary directory after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_sample_template(self, ID: int = 1, name: str = 'Test_Template',
                                templateType: str = 'DataType',
                                subtype: str = 'SubType',
                                description: str = 'Test Description') \
                               -> BaseTemplate:
        """Helper to create a sample BaseTemplate."""
        return BaseTemplate(ID=ID, name=name, templateType=templateType,
                           subtype=subtype, description=description)

    # Tests for count()

    def test_count_empty_database(self):
        """Test counting templates in an empty database."""
        self.assertEqual(self.repository.count(), 0)

    def test_count_after_deposit(self):
        """Test counting templates after depositing one."""
        template = self._create_sample_template(ID=1)
        self.repository.deposit(template)
        self.assertEqual(self.repository.count(), 1)

    def test_count_multiple_templates(self):
        """Test counting multiple templates."""
        for i in range(1, 4):
            template = self._create_sample_template(ID=i, name=f'Template_{i}')
            self.repository.deposit(template)
        self.assertEqual(self.repository.count(), 3)

    # Tests for exists()

    def test_exists_nonexistent_template(self):
        """Test checking existence of a non-existent template."""
        self.assertFalse(self.repository.exists(999))

    def test_exists_after_deposit(self):
        """Test checking existence after depositing a template."""
        template = self._create_sample_template(ID=1)
        self.repository.deposit(template)
        self.assertTrue(self.repository.exists(1))

    # Tests for getByType()

    def test_get_by_type_empty_database(self):
        """Test getting templates by type from empty database."""
        result = self.repository.getByType('NonExistentType')
        self.assertEqual(result, [])

    def test_get_by_type_matching(self):
        """Test getting templates by matching type."""
        template1 = self._create_sample_template(ID=1, templateType='Sensor')
        template2 = self._create_sample_template(ID=2, 
                                                 templateType='Calibration')
        template3 = self._create_sample_template(ID=3, templateType='Sensor')

        self.repository.deposit(template1)
        self.repository.deposit(template2)
        self.repository.deposit(template3)

        result = self.repository.getByType('Sensor')
        self.assertEqual(len(result), 2)
        ids = [t.ID for t in result]
        self.assertIn(1, ids)
        self.assertIn(3, ids)

    def test_get_by_type_no_match(self):
        """Test getting templates by type with no matches."""
        template = self._create_sample_template(ID=1, templateType='OnlyType')
        self.repository.deposit(template)

        result = self.repository.getByType('DifferentType')
        self.assertEqual(result, [])

    # Tests for getBySubtype()

    def test_get_by_subtype_empty_database(self):
        """Test getting templates by type and subtype from empty database."""
        result = self.repository.getBySubtype('Type', 'SubType')
        self.assertEqual(result, [])

    def test_get_by_subtype_matching(self):
        """Test getting templates by matching type and subtype."""
        template1 = self._create_sample_template(ID=1, templateType='Sensor',
                                                 subtype='Temperature')
        template2 = self._create_sample_template(ID=2, templateType='Sensor',
                                                 subtype='Pressure')
        template3 = self._create_sample_template(ID=3, 
                                                 templateType='Calibration',
                                                 subtype='Temperature')

        self.repository.deposit(template1)
        self.repository.deposit(template2)
        self.repository.deposit(template3)

        result = self.repository.getBySubtype('Sensor', 'Temperature')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].ID, 1)

    def test_get_by_subtype_no_match(self):
        """Test getting templates by type and subtype with no matches."""
        template = self._create_sample_template(ID=1, templateType='Type',
                                                subtype='Sub')
        self.repository.deposit(template)

        result = self.repository.getBySubtype('Different', 'SubType')
        self.assertEqual(result, [])

    # Tests for retrieveByID()

    def test_retrieve_by_id_nonexistent(self):
        """Test retrieving a non-existent template raises exception."""
        with self.assertRaises(TemplateNotFoundException):
            self.repository.retrieveByID(999)

    def test_retrieve_by_id_success(self):
        """Test successfully retrieving a template by ID."""
        template = self._create_sample_template(
            ID=7,
            name='MyTemplate',
            templateType='CustomType',
            subtype='CustomSubtype',
            description='Custom Description'
        )
        self.repository.deposit(template)

        retrieved = self.repository.retrieveByID(7)
        self.assertEqual(retrieved.ID, 7)
        self.assertEqual(retrieved.name, 'MyTemplate')
        self.assertEqual(retrieved.templateType, 'CustomType')
        self.assertEqual(retrieved.subtype, 'CustomSubtype')
        self.assertEqual(retrieved.description, 'Custom Description')

    def test_retrieve_by_id_preserves_metadata(self):
        """Test that metadata is preserved after retrieve."""
        template = self._create_sample_template(ID=5)
        # Metadata should be set even if empty
        self.repository.deposit(template)

        retrieved = self.repository.retrieveByID(5)
        self.assertIsNotNone(retrieved.metadata)

    # Tests for deposit()

    def test_deposit_new_template_with_id(self):
        """Test depositing a template with explicit ID."""
        template = self._create_sample_template(ID=100)
        result_id = self.repository.deposit(template)
        self.assertEqual(result_id, 100)
        self.assertTrue(self.repository.exists(100))

    def test_deposit_new_template_auto_assign_id(self):
        """Test depositing a template with None ID gets auto-assigned."""
        template = self._create_sample_template(ID=None)
        result_id = self.repository.deposit(template)
        self.assertGreater(result_id, 0)
        self.assertTrue(self.repository.exists(result_id))

    def test_deposit_new_template_zero_id_auto_assign(self):
        """Test depositing a template with ID=0 gets auto-assigned."""
        template = self._create_sample_template(ID=0)
        result_id = self.repository.deposit(template)
        self.assertGreater(result_id, 0)
        self.assertTrue(self.repository.exists(result_id))

    def test_deposit_multiple_templates_auto_increment_ids(self):
        """Test that auto-assigned IDs are unique for multiple deposits."""
        template1 = self._create_sample_template(ID=None, name='T1')
        template2 = self._create_sample_template(ID=None, name='T2')
        template3 = self._create_sample_template(ID=None, name='T3')

        id1 = self.repository.deposit(template1)
        id2 = self.repository.deposit(template2)
        id3 = self.repository.deposit(template3)

        # All IDs should be positive and unique
        self.assertGreater(id1, 0)
        self.assertGreater(id2, 0)
        self.assertGreater(id3, 0)
        self.assertNotEqual(id1, id2)
        self.assertNotEqual(id1, id3)
        self.assertNotEqual(id2, id3)

    # Tests for discard()

    def test_discard_nonexistent_raises(self):
        """Test discarding a non-existent template raises exception."""
        with self.assertRaises(TemplateNotFoundException):
            self.repository.discard(999)

    def test_discard_removes_template(self):
        """Test that discard removes the template from database."""
        template = self._create_sample_template(ID=15)
        self.repository.deposit(template)

        self.assertTrue(self.repository.exists(15))
        self.repository.discard(15)
        self.assertFalse(self.repository.exists(15))

    def test_discard_decrements_count(self):
        """Test that discard decrements the template count."""
        template1 = self._create_sample_template(ID=1)
        template2 = self._create_sample_template(ID=2)
        self.repository.deposit(template1)
        self.repository.deposit(template2)

        self.assertEqual(self.repository.count(), 2)
        self.repository.discard(1)
        self.assertEqual(self.repository.count(), 1)

    def test_discard_allows_reuse_of_id(self):
        """Test that ID can be reused after discard."""
        template1 = self._create_sample_template(ID=20, name='First')
        self.repository.deposit(template1)
        self.repository.discard(20)

        template2 = self._create_sample_template(ID=20, name='Second')
        self.repository.deposit(template2)

        retrieved = self.repository.retrieveByID(20)
        self.assertEqual(retrieved.name, 'Second')


if __name__ == '__main__':
    unittest.main()
