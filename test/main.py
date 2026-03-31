#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main test runner for GPCS unit tests.

Created on Sun Mar 29 15:27:41 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import argparse
from pathlib import Path
import sys
import unittest
import io


class SimpleTestResult(unittest.TextTestResult):
    """
    Custom test result that prints only one line per test.
    """
    def getDescription(self, test: unittest.TestCase) -> str:
        """Return only the test name without docstring."""
        return ' '.join(str(test).split()[:2])

class SimpleTestRunner(unittest.TextTestRunner):
    """
    Custom test runner with one-line output per test.
    """
    resultclass = SimpleTestResult

def discoverTests(testDir: str = '') -> unittest.TestSuite:
    """
    Discover all test files recursively in a specific directory.
    
    Parameters
    ----------
    testDir : str, optional
        The test directory to scan.
        The default is an empty string, i.e. './test' relative to the parent 
        directory of this file.
        
    Returns
    -------
    unittest.TestSuite
        A suite containing all discovered tests.
    """
    # Determine the test directory path
    if len(testDir) == 0:
        testPath = Path(__file__).parent.resolve()
    elif Path(testDir).is_absolute():
        testPath = Path(testDir).resolve()
    else:
        # Relative path - resolve relative to script location
        testPath = (Path(__file__).parent / testDir).resolve()

    # Add source directory to sys.path for imports
    sourceDirectory = testPath.parent / 'src'
    if str(sourceDirectory) not in sys.path:
        sys.path.insert(0, str(sourceDirectory))

    loader = unittest.TestLoader()
    return loader.discover(str(testPath), pattern = 'test_*.py')

def runTests(testDir: str = '', verbosity: int = 2) -> bool:
    """
    Run all discovered tests.
    
    Parameters
    ----------
    testDir : str, optional
        The test directory to scan. The default is an empty string.
    verbosity : int, optional
        Test output verbosity (0 = silent, 1 = basic, 2 = detailed).
        The default is 2.
        
    Returns
    -------
    bool
        True if all tests passed, False otherwise.
    """
    suite = discoverTests(testDir)
    runner = SimpleTestRunner(verbosity = verbosity)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == '__main__':
    # Parse the command line arguments
    parser = argparse.ArgumentParser(description = 'Run GPCS unit tests')
    parser.add_argument('--test-dir', type = str, default = '.', 
                        help = 'Test directory to scan (default: ".")')
    parser.add_argument('--verbose', '-v', action = 'store_true',
                        help = 'Verbose output')
    args = parser.parse_args()
    
    successful = runTests(args.test_dir, verbosity = 2 if args.verbose else 1)
    sys.exit(0 if successful else 1)
