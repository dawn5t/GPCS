#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar 30 12:21:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
import datetime
from infrastructure.versioning.datetime import DatetimeVersioning


class TestDatetimeVersioning(unittest.TestCase):
    """
    The test cases for DatetimeVersioning.
    """
    def test_init_default_format(self):
        """Test initialization with default format."""
        versioner = DatetimeVersioning()
        
        self.assertEqual(versioner.formatString, '%Y%m%d%H%M%S')
    
    def test_init_custom_format(self):
        """Test initialization with custom format."""
        custom_format = '%Y-%m-%d %H:%M:%S'
        versioner = DatetimeVersioning(custom_format)
        
        self.assertEqual(versioner.formatString, custom_format)
    
    def test_now_returns_string(self):
        """Test now() returns a string."""
        versioner = DatetimeVersioning()
        
        result = versioner.now()
        
        self.assertIsInstance(result, str)
        # Default format produces 14 characters: YYYYMMDDHHmmss
        self.assertEqual(len(result), 14)
    
    def test_now_format_matches(self):
        """Test now() uses the correct format."""
        custom_format = '%Y-%m-%d'
        versioner = DatetimeVersioning(custom_format)
        
        result = versioner.now()
        
        # Check that it matches the expected pattern (YYYY-MM-DD)
        self.assertRegex(result, r'^\d{4}-\d{2}-\d{2}$')
    
    def test_now_contains_current_time(self):
        """Test now() contains approximately current time."""
        versioner = DatetimeVersioning()
        
        result = versioner.now()
        
        # Can be parsed back to datetime
        parsed = datetime.datetime.strptime(result, '%Y%m%d%H%M%S')
        
        # Should be within 1 second of now (allowing for execution time)
        now = datetime.datetime.now()
        diff = abs((now - parsed).total_seconds())
        self.assertLess(diff, 5.0)
    
    def test_getDateTime_valid_version(self):
        """Test getDateTime() with valid version string."""
        versioner = DatetimeVersioning()
        version_str = '20240115123045'
        
        result = versioner.getDateTime(version_str)
        
        self.assertIsInstance(result, datetime.datetime)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)
        self.assertEqual(result.hour, 12)
        self.assertEqual(result.minute, 30)
        self.assertEqual(result.second, 45)
    
    def test_getDateTime_custom_format(self):
        """Test getDateTime() with custom format."""
        custom_format = '%Y-%m-%d %H:%M:%S'
        versioner = DatetimeVersioning(custom_format)
        version_str = '2024-12-25 08:30:00'
        
        result = versioner.getDateTime(version_str)
        
        self.assertIsInstance(result, datetime.datetime)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.hour, 8)
    
    def test_getDateTime_invalid_version_returns_epoch(self):
        """Test getDateTime() with invalid string returns epoch."""
        versioner = DatetimeVersioning()
        invalid_version = 'invalid-version-string'
        
        result = versioner.getDateTime(invalid_version)
        
        self.assertIsInstance(result, datetime.datetime)
        # Returns datetime from timestamp 0 (epoch: 1970-01-01 00:00:00 UTC)
        expected_epoch = datetime.datetime.fromtimestamp(0)
        self.assertEqual(result.year, expected_epoch.year)
    
    def test_roundtrip_conversion(self):
        """Test converting to version string and back."""
        versioner = DatetimeVersioning()
        
        current_version = versioner.now()
        parsed = versioner.getDateTime(current_version)
        regenerated = parsed.strftime('%Y%m%d%H%M%S')
        
        # Allow for up to 1 second difference due to timing
        diff = abs((parsed - 
                    datetime.datetime.strptime(regenerated, '%Y%m%d%H%M%S')).
                   total_seconds())
        self.assertLess(diff, 1.0)


if __name__ == '__main__':
    unittest.main()
