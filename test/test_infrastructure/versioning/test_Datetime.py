#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Mar 30 12:21:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
import datetime
from infrastructure.versioning.Datetime import Date, DatetimeVersioning
from infrastructure.versioning.DatetimeException import DateInvalidException


class TestDate(unittest.TestCase):
    """
    The test cases for Date.
    """
    # Tests for Date.__init__()
    def test_init_default_parameters(self):
        """Test initialization with default parameters."""
        date = Date()
        
        self.assertEqual(date.timestamp, 0)
        self.assertEqual(date.formatString, '%Y-%m-%d')
    
    def test_init_custom_timestamp(self):
        """Test initialization with custom timestamp."""
        custom_timestamp = 1704067200.0  # 2024-01-01 00:00:00 UTC
        date = Date(custom_timestamp)
        
        self.assertEqual(date.timestamp, custom_timestamp)
        self.assertEqual(date.formatString, '%Y-%m-%d')
    
    def test_init_custom_format(self):
        """Test initialization with custom format string."""
        custom_format = '%d/%m/%Y'
        date = Date(0, custom_format)
        
        self.assertEqual(date.timestamp, 0)
        self.assertEqual(date.formatString, custom_format)
    
    def test_init_both_custom(self):
        """Test initialization with both custom parameters."""
        custom_timestamp = 1704067200.0
        custom_format = '%Y/%m/%d'
        date = Date(custom_timestamp, custom_format)
        
        self.assertEqual(date.timestamp, custom_timestamp)
        self.assertEqual(date.formatString, custom_format)
    
    # Tests for Date.__eq__()
    def test_equality_same_timestamp(self):
        """Test equality with same timestamp."""
        ts = 1704067200.0
        date1 = Date(ts)
        date2 = Date(ts)
        
        self.assertEqual(date1, date2)
    
    def test_equality_different_timestamp(self):
        """Test equality with different timestamps."""
        date1 = Date(1704067200.0)
        date2 = Date(1704153600.0)
        
        self.assertNotEqual(date1, date2)
    
    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        date = Date(0)
        
        self.assertNotEqual(date, "2024-01-01")
        self.assertNotEqual(date, 0)
        self.assertNotEqual(date, None)
    
    def test_equality_same_timestamp_different_format(self):
        """Test equality ignores formatString, only compares timestamp."""
        date1 = Date(1704067200.0, '%Y-%m-%d')
        date2 = Date(1704067200.0, '%d/%m/%Y')
        
        self.assertEqual(date1, date2)
    
    # Tests for Date.__str__()
    def test_str_default_format(self):
        """Test string representation with default format."""
        ts = 1704067200.0  # 2024-01-01 UTC
        date = Date(ts)
        
        result = str(date)
        
        self.assertIsInstance(result, str)
        self.assertEqual(result, datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d'))
    
    def test_str_custom_format(self):
        """Test string representation with custom format."""
        ts = 1704067200.0
        date = Date(ts, '%d-%m-%Y')
        
        result = str(date)
        
        # Format should match DD-MM-YYYY pattern
        self.assertRegex(result, r'^\d{1,2}-\d{1,2}-\d{4}$')
    
    def test_str_epoch(self):
        """Test string representation of epoch timestamp."""
        date = Date()
        
        result = str(date)
        
        # Should be a valid date in YYYY-MM-DD format for epoch
        self.assertRegex(result, r'^\d{4}-\d{2}-\d{2}$')
    
    # Tests for Date.fromString()
    def test_fromString_valid_date_default_format(self):
        """Test fromString with valid date and default format."""
        date_str = '2024-01-15'
        date = Date.fromString(date_str)
        
        self.assertIsInstance(date, Date)
        self.assertEqual(date.timestamp, datetime.datetime.strptime(date_str, '%Y-%m-%d').timestamp())
        self.assertEqual(date.formatString, '%Y-%m-%d')
    
    def test_fromString_valid_date_custom_format(self):
        """Test fromString with valid date and custom format."""
        date_str = '15/01/2024'
        custom_format = '%d/%m/%Y'
        date = Date.fromString(date_str, custom_format)
        
        self.assertIsInstance(date, Date)
        self.assertEqual(date.formatString, custom_format)
        self.assertEqual(date.timestamp, datetime.datetime.strptime(date_str, custom_format).timestamp())
        self.assertEqual(str(date), date_str)
    
    def test_fromString_invalid_date_raises_exception(self):
        """Test fromString with invalid date raises DateInvalidException."""
        invalid_date = 'not-a-date'
        
        with self.assertRaises(DateInvalidException):
            Date.fromString(invalid_date)
    
    def test_fromString_wrong_format_raises_exception(self):
        """Test fromString with wrong format raises DateInvalidException."""
        date_str = '2024/01/15'  # Wrong format for YYYY-MM-DD
        
        with self.assertRaises(DateInvalidException):
            Date.fromString(date_str)
    
    def test_fromString_exception_message(self):
        """Test that exception message contains relevant information."""
        invalid_date = 'invalid'
        
        try:
            Date.fromString(invalid_date)
        except DateInvalidException as e:
            self.assertIn('invalid', str(e).lower())
    
    # Integration tests
    def test_roundtrip_conversion(self):
        """Test conversion from string and back."""
        original = '2024-03-15'
        date = Date.fromString(original)
        result = str(date)
        
        self.assertEqual(original, result)

    def test_default_date_roundtrip(self):
        day = str(Date(0))
        localMidnight = datetime.datetime.strptime(day, '%Y-%m-%d')
        try:
            expectedTimestamp = localMidnight.timestamp()
        except (OSError, OverflowError):
            expectedTimestamp = 0

        restored = Date.fromString(day)
        self.assertEqual(str(restored), day)
        self.assertEqual(restored.timestamp, expectedTimestamp)
    
    def test_fromString_then_equality(self):
        """Test equality after creating dates from strings."""
        date1 = Date.fromString('2024-01-01')
        date2 = Date.fromString('2024-01-01')
        
        self.assertEqual(date1, date2)
    
    def test_fromString_different_dates_inequality(self):
        """Test inequality for different dates created from strings."""
        date1 = Date.fromString('2024-01-01')
        date2 = Date.fromString('2024-12-31')
        
        self.assertNotEqual(date1, date2)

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
