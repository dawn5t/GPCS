#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 15:29:26 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import datetime
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import BaseStaticResource


class TestStaticResource(unittest.TestCase):
    """
    The test cases for BaseStaticResource.
    """
    def setUp(self):
        self.tempDirectory = tempfile.mkdtemp()
        self.config = BaseDatabaseConfig(self.tempDirectory)
    
    def tearDown(self):
        if os.path.exists(self.tempDirectory):
            shutil.rmtree(self.tempDirectory)
    
    def test_dataDirectory(self):
        
        database = BaseStaticResource(self.config, 'name')
        itemID = 1
        directory = database.dataDirectory(itemID)
        self.assertIsInstance(directory, str)
        self.assertEqual(Path(directory),
                         Path(self.config.staticPath) / 'name' / str(itemID))
    
    def test_dataDirectory_invalidID(self):
        database = BaseStaticResource(self.config, 'name')
        itemID = -1
        self.assertEqual(database.dataDirectory(itemID), '')
    
    def test_count_empty(self):
        database = BaseStaticResource(self.config, 'count_test')
        self.assertEqual(database.count(), 0)
    
    def test_count_with_entries(self):
        database = BaseStaticResource(self.config, 'count_test2')
        
        # Create some test directories
        os.makedirs('{}/1'.format(database.path))
        os.makedirs('{}/5'.format(database.path))
        os.makedirs('{}/10'.format(database.path))
        
        self.assertEqual(database.count(), 3)
    
    def test_idList_empty(self):
        database = BaseStaticResource(self.config, 'idlist_test')
        self.assertEqual(database.idList(), [])
    
    def test_idList_with_entries(self):
        database = BaseStaticResource(self.config, 'idlist_test2')
        
        # Create some test directories
        os.makedirs('{}/10'.format(database.path))
        os.makedirs('{}/3'.format(database.path))
        os.makedirs('{}/7'.format(database.path))
        
        idList = database.idList()
        # The list should be sorted: 3, 7, 10
        self.assertEqual(idList, [3, 7, 10])
    
    def test_idList_ignores_non_digits(self):
        database = BaseStaticResource(self.config, 'idlist_test3')
        
        # Create numeric and non-numeric directories
        os.makedirs('{}/5'.format(database.path))
        os.makedirs('{}/non_numeric_dir'.format(database.path))
        os.makedirs('{}/12'.format(database.path))
        
        idList = database.idList()
        self.assertEqual(idList, [5, 12])
    
    def test_exists_false(self):
        database = BaseStaticResource(self.config, 'exists_test')
        self.assertFalse(database.exists(1))
    
    def test_exists_true(self):
        database = BaseStaticResource(self.config, 'exists_test2')
        
        # Create a test directory
        os.makedirs('{}/1'.format(database.path))
        
        self.assertTrue(database.exists(1))
    
    def test_getAvailableIntID_empty(self):
        database = BaseStaticResource(self.config, 'available_id_test')
        
        # When empty, should return 1
        self.assertEqual(database.getAvailableIntID(), 1)
    
    def test_getAvailableIntID_with_entries(self):
        database = BaseStaticResource(self.config, 'available_id_test2')
        
        # Create some test directories
        os.makedirs('{}/1'.format(database.path))
        os.makedirs('{}/3'.format(database.path))
        os.makedirs('{}/5'.format(database.path))
        
        # Should return max(1, 3, 5) + 1 = 6
        self.assertEqual(database.getAvailableIntID(), 6)
    
    def test_getAvailableIntID_consecutive(self):
        database = BaseStaticResource(self.config, 'available_id_test3')
        
        # Create consecutive IDs
        for i in range(1, 20):
            os.makedirs('{}/{}'.format(database.path, i))
        
        # Should return 20
        self.assertEqual(database.getAvailableIntID(), 20)
    
    def test_getCurrentTime(self):
        database = BaseStaticResource(self.config, 'time_test')
        timestamp = database.getCurrentTime()
        
        # Timestamp should be a non-empty string
        self.assertIsInstance(timestamp, str)
        self.assertTrue(len(timestamp) > 0)
    
    def test_parseTime(self):
        database = BaseStaticResource(self.config, 'parse_time_test')
        
        # Get current timestamp and parse it back
        timestamp = database.getCurrentTime()
        parsedTime = database.parseTime(timestamp)
        
        # Should return a datetime object
        self.assertIsInstance(parsedTime, datetime.datetime)


if __name__ == '__main__':
    unittest.main()
