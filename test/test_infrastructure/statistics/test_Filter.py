#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May  7 12:08:25 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.statistics.Filter import BaseStatisticalFilter, CvFilter


class TestBaseStatisticalFilter(unittest.TestCase):
    """
    The test cases for BaseStatisticalFilter.
    """
    # Tests for __call__()
    def test_call_returns_same_samples(self):
        samples = [1, 2, 3, 4, 5]
        filter_func = BaseStatisticalFilter()
        result = filter_func(samples)
        self.assertEqual(result, samples)

    def test_call_with_empty_list(self):
        samples = []
        filter_func = BaseStatisticalFilter()
        result = filter_func(samples)
        self.assertEqual(result, [])

    # Tests for filterIndex()
    def test_filterIndex_returns_all_indexes(self):
        samples = ['a', 'b', 'c']
        filter_func = BaseStatisticalFilter()
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [0, 1, 2])

    def test_filterIndex_with_empty_list(self):
        samples = []
        filter_func = BaseStatisticalFilter()
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [])

class TestCvFilter(unittest.TestCase):
    """
    The test cases for CvFilter.
    """
    # Tests for __init__()
    def test_init_with_default_minSamples(self):
        filter_func = CvFilter(maxCV=0.5)
        self.assertEqual(filter_func.minSamples, 1)

    def test_init_with_custom_minSamples(self):
        filter_func = CvFilter(maxCV=0.5, minSamples=3)
        self.assertEqual(filter_func.minSamples, 3)

    def test_init_with_meanThreshold(self):
        filter_func = CvFilter(maxCV=0.5, meanThreshold=10.0)
        self.assertEqual(filter_func.meanThreshold, 10.0)

    def test_init_stores_maxCV(self):
        filter_func = CvFilter(maxCV=0.75)
        self.assertEqual(filter_func.maxCV, 0.75)

    # Tests for __call__()
    def test_call_with_empty_samples(self):
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func([])
        self.assertEqual(result, [])

    def test_call_with_single_sample(self):
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func([42])
        self.assertEqual(result, [42])

    def test_call_with_samples_below_maxCV(self):
        samples = [10, 10, 10, 10]
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func(samples)
        self.assertEqual(result, samples)

    def test_call_filters_to_reduce_cv(self):
        samples = [10, 10, 10, 100]
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func(samples)
        self.assertEqual(result, [10, 10, 10])

    def test_call_returns_empty_when_cv_unfixable(self):
        samples = [1, 100]
        filter_func = CvFilter(maxCV=0.1, minSamples=2)
        result = filter_func(samples)
        self.assertEqual(result, [])

    def test_call_respects_effective_minSamples(self):
        samples = [10, 10, 20, 20]
        filter_func = CvFilter(maxCV=0.3, minSamples=3)
        result = filter_func(samples)
        self.assertEqual(len(result), 3)

    def test_call_with_meanThreshold_filters_skip_cv_filtering(self):
        samples = [1, 1, 1, 10]
        filter_func = CvFilter(maxCV=0.5, meanThreshold=5.0)
        result = filter_func(samples)
        self.assertEqual(result, [1, 1, 1, 10])

    def test_call_with_meanThreshold_normal_filtering(self):
        samples = [10, 10, 10, 100]
        filter_func = CvFilter(maxCV=0.5, meanThreshold=5.0)
        result = filter_func(samples)
        self.assertNotEqual(result, samples)

    # Tests for filterIndex()
    def test_filterIndex_with_empty_samples(self):
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func.filterIndex([])
        self.assertEqual(result, [])

    def test_filterIndex_with_single_sample(self):
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func.filterIndex([42])
        self.assertEqual(result, [0])

    def test_filterIndex_with_samples_below_maxCV(self):
        samples = [10, 10, 10, 10]
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [0, 1, 2, 3])

    def test_filterIndex_filters_to_reduce_cv(self):
        samples = [10, 10, 10, 100]
        filter_func = CvFilter(maxCV=0.5)
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [0, 1, 2])

    def test_filterIndex_returns_empty_when_cv_unfixable(self):
        samples = [1, 100]
        filter_func = CvFilter(maxCV=0.1, minSamples=2)
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [])

    def test_filterIndex_respects_effective_minSamples(self):
        samples = [10, 10, 20, 20]
        filter_func = CvFilter(maxCV=0.3, minSamples=3)
        result = filter_func.filterIndex(samples)
        self.assertEqual(len(result), 3)

    def test_filterIndex_with_meanThreshold_filters_skip_cv_filtering(self):
        samples = [1, 1, 1, 10]
        filter_func = CvFilter(maxCV=0.5, meanThreshold=5.0)
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [0, 1, 2, 3])

    def test_filterIndex_with_meanThreshold_normal_filtering(self):
        samples = [10, 10, 10, 100]
        filter_func = CvFilter(maxCV=0.5, meanThreshold=5.0)
        result = filter_func.filterIndex(samples)
        self.assertEqual(result, [0, 1, 2])


if __name__ == '__main__':
    unittest.main()
