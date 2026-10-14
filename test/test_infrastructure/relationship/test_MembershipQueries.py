"""Positive regression tests for the two legacy relationship membership filters."""
import tempfile
import unittest
from application.query.Context import ContextQuery
from application.query.Experiment import ExperimentQuery
from application.query.Filter import QueryFilter
from application.query.Pagination import PaginationOption
from test_infrastructure.relationship.fixtures import makeDataset


class MembershipQueryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.config, _ = makeDataset(self.temporary.name)

    def test_experiment_context_and_part_membership_matches_existing_data(self):
        query = ExperimentQuery(self.config)
        contexts = query.view([QueryFilter("contextID", "=", "1")])
        self.assertEqual(contexts.IDs, [1, 2])
        parts = query.view([QueryFilter("partID", "=", "3")])
        self.assertEqual(parts.IDs, [1, 3])
        self.assertEqual(parts.pagination.itemCount, 2)
        mixed = query.view([QueryFilter("partID", "=", "3"),
                            QueryFilter("name", "=", "Experiment 3")])
        self.assertEqual(mixed.IDs, [3])

    def test_context_nested_part_membership_and_filtered_pagination(self):
        query = ContextQuery(self.config)
        filters = [QueryFilter("partID", "=", "3")]
        first = query.view(filters, PaginationOption(0, 1))
        second = query.view(filters, PaginationOption(1, 1))
        third = query.view(filters, PaginationOption(2, 1))
        self.assertEqual(first.IDs, [1])
        self.assertEqual(second.IDs, [2])
        self.assertEqual(third.IDs, [])
        for result in (first, second, third):
            self.assertEqual(result.pagination.itemCount, 2)
            self.assertEqual(result.pagination.pageCount, 2)
        self.assertEqual(third.pagination.pageIndex, 2)
        self.assertEqual(query.view([QueryFilter("partID", "=", "999")]).IDs, [])

    def test_experiment_filtered_pagination_keeps_count_beyond_last_page(self):
        query = ExperimentQuery(self.config)
        filters = [QueryFilter("contextID", "=", "1")]
        first = query.view(filters, PaginationOption(0, 1))
        second = query.view(filters, PaginationOption(1, 1))
        third = query.view(filters, PaginationOption(2, 1))
        self.assertEqual(first.IDs + second.IDs, [1, 2])
        self.assertEqual(third.IDs, [])
        self.assertEqual(third.pagination.itemCount, 2)
        self.assertEqual(third.pagination.pageCount, 2)
        self.assertEqual(third.pagination.pageIndex, 2)
