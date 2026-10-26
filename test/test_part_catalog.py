"""Catalog summaries reuse only page entities and preserve full-sequence identity."""
import tempfile
import unittest
from unittest.mock import Mock, patch
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import PartDB
from model.part.PartRepository import BasePartRepository
from model.part.Part import BasePart
from model.part.Functionality import RbsFunctionality
from model.part.Sequence import PartSequence
from application.query.Part import PartQuery
from application.query.Pagination import PaginationOption


class PartCatalogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repository = BasePartRepository(PartDB(BaseDatabaseConfig(folder.name)))
        for index in range(3):
            self.repository.deposit(BasePart(None, RbsFunctionality('rbs'),
                name=f'Part {index}', sequence=PartSequence('ATGC', insertStart=1, insertStop=3)))
        self.query = PartQuery.__new__(PartQuery)
        self.query.repository = self.repository

    def test_query_reuses_page_entities_without_detail_reads(self):
        with patch.object(self.repository, 'retrieveByID', wraps=self.repository.retrieveByID) as retrieve:
            result = self.query.view(pagination=PaginationOption(0, 1))
        self.assertEqual(retrieve.call_count, 1)
        self.assertEqual(len(result.strengthDetails), 1)
        self.assertEqual(result.sequences, ['TG'])
        self.assertEqual(result.strengthDetails[0].sequence.sequence, 'ATGC')
        self.assertEqual(result.strengthDetails[0].properties, [])
        self.assertIsNone(result.strengthDetails[0].references)

    def test_second_page_keeps_only_selected_entity(self):
        with patch.object(self.repository, 'retrieveByID', wraps=self.repository.retrieveByID) as retrieve:
            result = self.query.view(pagination=PaginationOption(1, 1))
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual(len(result.strengthDetails), 1)
        self.assertEqual(result.strengthDetails[0].name, 'Part 1')
        self.assertEqual(result.strengthDetails[0].ID, result.IDs[0])

    def test_property_preview_reuses_only_selected_page(self):
        predicate = Mock()
        predicate.names.return_value = []
        predicate.matchAny.return_value = True
        with patch.object(self.repository, 'retrieveByID', wraps=self.repository.retrieveByID) as retrieve:
            result = self.repository.previewByProperty(predicate, startIndex=1, size=1)
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual(len(result.parts), 1)
        self.assertEqual(result.parts[0].ID, result.IDs[0])

    def test_out_of_range_page_has_no_strength_details(self):
        result = self.query.view(pagination=PaginationOption(9, 1))
        self.assertEqual(result.IDs, [])
        self.assertEqual(result.strengthDetails, [])


if __name__ == '__main__':
    unittest.main()
