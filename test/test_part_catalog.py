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
        self.assertEqual(len(result.propertyDetails), 1)
        self.assertEqual(result.sequences, ['TG'])
        self.assertEqual(result.propertyDetails[0].sequence.sequence, 'ATGC')
        self.assertEqual(result.propertyDetails[0].properties, [])
        self.assertIsNone(result.propertyDetails[0].references)

    def test_second_page_keeps_only_selected_entity(self):
        with patch.object(self.repository, 'retrieveByID', wraps=self.repository.retrieveByID) as retrieve:
            result = self.query.view(pagination=PaginationOption(1, 1))
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual(len(result.propertyDetails), 1)
        self.assertEqual(result.propertyDetails[0].name, 'Part 1')
        self.assertEqual(result.propertyDetails[0].ID, result.IDs[0])

    def test_property_preview_reuses_only_selected_page(self):
        predicate = Mock()
        predicate.names.return_value = []
        predicate.matchAny.return_value = True
        with patch.object(self.repository, 'retrieveByID', wraps=self.repository.retrieveByID) as retrieve:
            result = self.repository.previewByProperty(predicate, startIndex=1, size=1)
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual(len(result.parts), 1)
        self.assertEqual(result.parts[0].ID, result.IDs[0])

    def test_out_of_range_page_has_no_property_details(self):
        result = self.query.view(pagination=PaginationOption(9, 1))
        self.assertEqual(result.IDs, [])
        self.assertEqual(result.propertyDetails, [])


    def test_catalog_contains_all_property_kinds_for_the_selected_part(self):
        from model.part.Property import BaseProperty
        from model.part.PropertyCollection import ConditionalProperty, PropertyList
        from model.part.PropertyModel import BasePropertyModel
        from model.environment.Environment import BaseEnvironment
        from model.quantity.Measure import BaseMeasure
        part = self.repository.retrieveByID(1)
        part.functionality.models = [BasePropertyModel('fixture', [
            ConditionalProperty(name, {BaseEnvironment(): PropertyList({
                BaseProperty(name, BaseMeasure(name, value, unit))})})
            for name, value, unit in [('strength', 0, 'RPU'), ('length', 4, 'bp')]])]
        self.repository.deposit(part)
        result = self.query.view(pagination=PaginationOption(0, 1))
        self.assertTrue(result.successful)
        self.assertEqual({item.name: item.property.value
                          for item in result.propertyDetails[0].properties},
                         {'strength': 0, 'length': 4})
        self.assertEqual(len(result.propertyDetails), 1)
        self.assertEqual(result.propertyDetails[0].sequence.sequence, 'ATGC')

    def test_measurement_identity_is_a_digest(self):
        from application.query.MeasurementIdentity import measurementIdentity
        identity = measurementIdentity(1, {'measure': {'value': 0, 'unit': 'RPU'}})
        self.assertRegex(identity, r'^[0-9a-f]{64}$')


if __name__ == '__main__':
    unittest.main()
