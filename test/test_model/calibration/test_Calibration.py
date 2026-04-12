#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Apr 12 12:54:51 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.calibration.Calibration import BaseCalibration


class TestBaseCalibration(unittest.TestCase):
    """
    The test cases for BaseCalibration.
    """
    # Tests for BaseCalibration.__init__()
    def test_initialization_with_required_params(self):
        """Test creating a calibration with required parameters only."""
        calibration = BaseCalibration(1, [10, 20])

        self.assertEqual(calibration.ID, 1)
        self.assertEqual(calibration.partIDs, [10, 20])
        self.assertIsInstance(calibration.contextIDs, list)
        self.assertEqual(len(calibration.contextIDs), 0)
        self.assertIsInstance(calibration.experimentIDs, list)
        self.assertEqual(len(calibration.experimentIDs), 0)
        self.assertEqual(calibration.name, '')
        self.assertEqual(calibration.date, '')
        self.assertEqual(calibration.author, '')
        self.assertEqual(calibration.calibrationType, '')

    def test_initialization_with_all_params(self):
        """Test creating a calibration with all parameters."""
        calibration = BaseCalibration(
            ID=2,
            partIDs=[30, 40, 50],
            contextIDs=[1, 2],
            experimentIDs=[5, 6],
            name='test_calibration',
            date='2026-04-12',
            author='Tz Wang',
            calibrationType='promoter_strength'
        )

        self.assertEqual(calibration.ID, 2)
        self.assertEqual(calibration.partIDs, [30, 40, 50])
        self.assertEqual(calibration.contextIDs, [1, 2])
        self.assertEqual(calibration.experimentIDs, [5, 6])
        self.assertEqual(calibration.name, 'test_calibration')
        self.assertEqual(calibration.date, '2026-04-12')
        self.assertEqual(calibration.author, 'Tz Wang')
        self.assertEqual(calibration.calibrationType, 'promoter_strength')

    def test_initialization_default_empty_lists(self):
        """Test that contextIDs and experimentIDs default to empty lists."""
        calibration = BaseCalibration(3, [60])

        self.assertIsInstance(calibration.contextIDs, list)
        self.assertEqual(calibration.contextIDs, [])
        self.assertIsInstance(calibration.experimentIDs, list)
        self.assertEqual(calibration.experimentIDs, [])

    def test_initialization_with_none_lists(self):
        """Test that None lists are converted to empty lists."""
        calibration = BaseCalibration(
            ID=4,
            partIDs=[70],
            contextIDs=None,
            experimentIDs=None
        )

        self.assertEqual(calibration.contextIDs, [])
        self.assertEqual(calibration.experimentIDs, [])

    def test_initialization_with_single_part(self):
        """Test creating a calibration with single part ID."""
        calibration = BaseCalibration(5, [80])

        self.assertEqual(calibration.partIDs, [80])
        self.assertEqual(len(calibration.partIDs), 1)

    def test_initialization_with_empty_part_list(self):
        """Test creating a calibration with empty part IDs list."""
        calibration = BaseCalibration(6, [])

        self.assertEqual(calibration.partIDs, [])
        self.assertEqual(len(calibration.partIDs), 0)


if __name__ == '__main__':
    unittest.main()
