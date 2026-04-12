#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Apr 12 12:59:19 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import CalibrationDB
from model.calibration.Calibration import BaseCalibration
from model.calibration.CalibrationRepository import BaseCalibrationRepository
from model.calibration.CalibrationException import CalibrationNotFoundException


class TestBaseCalibrationRepository(unittest.TestCase):
    """
    The test cases for BaseCalibrationRepository.
    """
    def setUp(self) -> None:
        """Create a temporary database and directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        config = BaseDatabaseConfig(self.temp_dir)
        self.database = CalibrationDB(config)
        self.repository = BaseCalibrationRepository(self.database)

    def tearDown(self) -> None:
        """Clean up temporary directory after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # Tests for __init__() and basic setup
    def test_init_creates_repository_with_database(self):
        """Test repository initialization with database."""
        self.assertIsNotNone(self.repository.database)
        self.assertTrue(os.path.exists(self.repository.database.path))

    # Tests for count()
    def test_count_empty_database_returns_zero(self):
        """Test count on empty database returns 0."""
        count = self.repository.count()

        self.assertIsInstance(count, int)
        self.assertEqual(count, 0)

    def test_count_after_deposit_increases(self):
        """Test count increases after depositing a calibration."""
        # Deposit one calibration
        calibration = BaseCalibration(0, [10, 20], name='Test_Calibration')
        self.repository.deposit(calibration)

        count = self.repository.count()

        self.assertEqual(count, 1)

    def test_count_after_multiple_deposits(self):
        """Test count with multiple calibrations."""
        for i in range(3):
            calibration = BaseCalibration(0, [i], name=f'Calibration_{i}')
            self.repository.deposit(calibration)

        count = self.repository.count()

        self.assertEqual(count, 3)

    # Tests for exists()
    def test_exists_new_id_returns_false(self):
        """Test exists returns False for new ID."""
        self.assertFalse(self.repository.exists(999))

    def test_exists_after_deposit_returns_true(self):
        """Test exists returns True after depositing calibration."""
        calibration = BaseCalibration(0, [10], name='Test_Calibration')
        ID = self.repository.deposit(calibration)

        self.assertTrue(self.repository.exists(ID))

    def test_exists_after_discard_returns_false(self):
        """Test exists returns False after discarding calibration."""
        calibration = BaseCalibration(0, [10], name='Test_Calibration')
        ID = self.repository.deposit(calibration)

        self.assertTrue(self.repository.exists(ID))

        self.repository.discard(ID)

        self.assertFalse(self.repository.exists(ID))

    # Tests for availableFilters()
    def test_available_filters_returns_list(self):
        """Test that availableFilters returns a list."""
        filters = self.repository.availableFilters()

        self.assertIsInstance(filters, list)
        self.assertIn('ID', filters)
        self.assertIn('name', filters)
        self.assertIn('date', filters)
        self.assertIn('author', filters)
        self.assertIn('partID', filters)
        self.assertIn('contextID', filters)
        self.assertIn('experimentID', filters)

    def test_available_filters_length(self):
        """Test that availableFilters returns expected number of filters."""
        filters = self.repository.availableFilters()

        self.assertEqual(len(filters), 7)

    # Tests for valueType()
    def test_value_type_returns_correct_types(self):
        """Test that valueType returns correct types for each filter."""
        self.assertIs(self.repository.valueType('ID'), int)
        self.assertIs(self.repository.valueType('name'), str)
        self.assertIs(self.repository.valueType('date'), str)
        self.assertIs(self.repository.valueType('author'), str)
        self.assertIs(self.repository.valueType('partID'), int)
        self.assertIs(self.repository.valueType('contextID'), int)
        self.assertIs(self.repository.valueType('experimentID'), int)

    def test_value_type_unknown_filter_returns_none(self):
        """Test valueType returns None for unknown filter."""
        result = self.repository.valueType('unknown_filter')

        self.assertIsNone(result)

    # Tests for deposit() and retrieveByID()
    def test_deposit_and_retrieve_minimal_calibration(self):
        """Test deposit and retrieve for minimal calibration."""
        calibration = BaseCalibration(0, [10, 20], name='Minimal_Test')

        ID = self.repository.deposit(calibration)

        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)

        retrieved = self.repository.retrieveByID(ID)

        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, ID)
        self.assertEqual(retrieved.name, 'Minimal_Test')
        self.assertEqual(retrieved.partIDs, [10, 20])

    def test_deposit_and_retrieve_full_calibration(self):
        """Test deposit and retrieve for full calibration with all fields."""
        calibration = BaseCalibration(
            ID=0,
            partIDs=[30, 40, 50],
            contextIDs=[1, 2],
            experimentIDs=[5, 6],
            name='Full_Test',
            date='2026-04-12',
            author='Tz Wang',
            calibrationType='promoter_strength'
        )

        ID = self.repository.deposit(calibration)

        retrieved = self.repository.retrieveByID(ID)

        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.ID, ID)
        self.assertEqual(retrieved.name, 'Full_Test')
        self.assertEqual(retrieved.partIDs, [30, 40, 50])
        self.assertEqual(retrieved.contextIDs, [1, 2])
        self.assertEqual(retrieved.experimentIDs, [5, 6])
        self.assertEqual(retrieved.calibrationType, 'promoter_strength')

    def test_deposit_with_custom_id(self):
        """Test deposit with user-specified ID."""
        # Note: deposit() generates new ID if the custom ID doesn't exist
        # Only uses custom ID for updates (when ID already exists)
        calibration = BaseCalibration(0, [70], name='Custom_ID_Test')

        ID = self.repository.deposit(calibration)

        # ID should be generated since 0 doesn't exist
        self.assertIsInstance(ID, int)
        self.assertGreater(ID, 0)

    def test_deposit_preserves_empty_date(self):
        """Test that deposit preserves empty date (date not auto-generated)."""
        calibration = BaseCalibration(0, [80], name='Date_Test')
        calibration.date = ''  # Explicitly set empty date

        ID = self.repository.deposit(calibration)

        retrieved = self.repository.retrieveByID(ID)

        # deposit() doesn't generate date automatically - only create() does
        # The empty date is preserved as-is
        self.assertEqual(retrieved.date, '')

    # Tests for create()
    def test_create_returns_new_calibration(self):
        """Test that create returns a new BaseCalibration object."""
        calibration = self.repository.create()

        self.assertIsInstance(calibration, BaseCalibration)
        self.assertGreater(calibration.ID, 0)
        self.assertEqual(calibration.partIDs, [])
        self.assertIsNotNone(calibration.date)

    def test_create_increases_count(self):
        """Test that create increases the database count."""
        initial_count = self.repository.count()

        self.repository.create()

        new_count = self.repository.count()
        self.assertEqual(new_count, initial_count + 1)

    # Tests for discard()
    def test_discard_valid_calibration_removes_it(self):
        """Test discarding a valid calibration removes all its files."""
        calibration = BaseCalibration(0, [90], name='Discard_Test')
        ID = self.repository.deposit(calibration)

        dataDir = self.database.dataDirectory(ID)
        metaFile = os.path.join(dataDir, 'meta.txt')

        # Verify file exists
        self.assertTrue(os.path.exists(metaFile))

        # Discard the calibration
        self.repository.discard(ID)

        # Verify directory is removed
        self.assertFalse(os.path.exists(dataDir))

    def test_discard_nonexistent_calibration_raises_exception(self):
        """Test discarding nonexistent calibration."""
        with self.assertRaises(CalibrationNotFoundException):
            self.repository.discard(999)

    # Tests for retrieveByID exceptions
    def test_retrieve_by_id_nonexistent_raises_exception(self):
        """
        Test retrieving nonexistent ID raises CalibrationNotFoundException.
        """
        with self.assertRaises(CalibrationNotFoundException):
            self.repository.retrieveByID(999)

    # Tests for preview()
    def test_preview_empty_database(self):
        """Test preview on empty database."""
        result = self.repository.preview()

        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 0)
        self.assertEqual(len(result.names), 0)

    def test_preview_with_calibrations(self):
        """Test preview returns correct calibration data."""
        for i in range(3):
            calibration = BaseCalibration(0, [i], name=f'Calibration_{i}')
            self.repository.deposit(calibration)

        result = self.repository.preview()

        self.assertIsNotNone(result)
        self.assertEqual(len(result.IDs), 3)
        self.assertEqual(len(result.names), 3)

    def test_preview_pagination(self):
        """Test preview pagination with startIndex and size."""
        # Deposit 10 calibrations
        for i in range(10):
            calibration = BaseCalibration(0, [i], name=f'Calibration_{i}')
            self.repository.deposit(calibration)

        # Get page 2 with size 3 (should get items 6, 7, 8)
        result = self.repository.preview(startIndex=5, size=3)

        self.assertEqual(len(result.IDs), 3)


if __name__ == '__main__':
    unittest.main()
