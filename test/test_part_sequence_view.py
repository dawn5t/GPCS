"""Sequence query contracts against a disposable persisted dataset."""
import hashlib
import tempfile
import unittest

from application.query.Part import PartQuery, PartSequenceView, PartRegion
from application.query.Pagination import PaginationOption
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from model.part.Functionality import RbsFunctionality
from model.part.Part import BasePart
from model.part.PartRepository import BasePartRepository
from model.part.Sequence import PartSequence, RegionAnnotation


class PartSequenceQueryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = BaseServiceConfig(staticResourcePath=folder.name)
        self.repository = BasePartRepository(PartDB(self.config.staticResource))
        self.query = PartQuery(self.config)

    def test_catalog_has_empty_annotation_fields_even_for_annotated_parts(self):
        sequence = PartSequence('ATCG', regions=[RegionAnnotation(0, 2, 'fixture')],
                                sourceFiles=[{'format': 'synthetic'}])
        sequence.updateSequence('ATCGA')
        self.repository.deposit(BasePart(1, RbsFunctionality(), sequence=sequence))

        result = self.query.view(pagination=PaginationOption(0, 1))

        self.assertTrue(result.successful)
        view = result.propertyDetails[0].sequence
        self.assertEqual(view.sequence, 'ATCGA')
        self.assertFalse(hasattr(view, 'featuresVersion'))
        self.assertEqual(view.features, [])
        self.assertEqual(view.featureCoordinateSystem, 'zero-based-half-open')
        self.assertFalse(hasattr(view, 'sequenceSha256'))
        self.assertEqual(view.sourceFiles, [])
        self.assertEqual(view.annotationHistory, [])


    def test_detail_preserves_annotation_metadata_and_history(self):
        sequence = PartSequence('ATCG', regions=[RegionAnnotation(0, 2, 'fixture')],
                                sourceFiles=[{'format': 'synthetic', 'sha256': 'source-digest'}])
        sequence.updateSequence('ATCGA')
        self.repository.deposit(BasePart(1, RbsFunctionality(), sequence=sequence))

        result = self.query.viewDetail(1)

        self.assertTrue(result.successful)
        view = result.sequence
        self.assertFalse(hasattr(view, 'featuresVersion'))
        self.assertEqual(view.featureCoordinateSystem, 'zero-based-half-open')
        self.assertFalse(hasattr(view, 'sequenceSha256'))
        self.assertEqual(view.features[0]['label'], 'fixture')
        self.assertEqual(view.features[0]['status'], 'stale')
        self.assertEqual(view.sourceFiles, [{'format': 'synthetic', 'sha256': 'source-digest'}])
        self.assertEqual(len(view.annotationHistory), 1)
        self.assertEqual(view.annotationHistory[0]['sequence'], 'ATCG')
        self.assertEqual(view.annotationHistory[0]['features'][0]['status'], 'unverified')
        self.assertEqual(view.regions, [])

    def test_detail_without_annotations_has_complete_empty_metadata(self):
        self.repository.deposit(BasePart(1, RbsFunctionality(), sequence=PartSequence('ATCG')))

        view = self.query.viewDetail(1).sequence

        self.assertFalse(hasattr(view, 'featuresVersion'))
        self.assertEqual(view.featureCoordinateSystem, 'zero-based-half-open')
        self.assertFalse(hasattr(view, 'sequenceSha256'))
        self.assertEqual(view.features, [])
        self.assertEqual(view.sourceFiles, [])
        self.assertEqual(view.annotationHistory, [])

    def test_annotation_defaults_are_independent_between_views(self):
        first = PartSequenceView('ATCG')
        second = PartSequenceView('ATCG')
        first.features.append({'label': 'temporary'})
        first.sourceFiles.append({'format': 'temporary'})
        first.annotationHistory.append({'sequence': 'old'})

        self.assertEqual(second.features, [])
        self.assertEqual(second.sourceFiles, [])
        self.assertEqual(second.annotationHistory, [])

    def test_existing_positional_constructor_keeps_sequence_coordinates(self):
        view = PartSequenceView('ATCG', 2, 1, 3, [PartRegion(0, 2, 'fixture')])

        self.assertEqual((view.sequence, view.start, view.insertStart, view.insertStop),
                         ('ATCG', 2, 1, 3))
        self.assertEqual(view.regions[0].annotation, 'fixture')

    def test_view_owns_nested_annotation_values(self):
        sequence = PartSequence('ATCG')
        sequence.annotate(0, 2, 'fixture')
        sequence.features[0]['source']['extension'] = {'notes': ['original']}
        self.repository.deposit(BasePart(1, RbsFunctionality(), sequence=sequence))
        first = self.query.viewDetail(1).sequence
        first.features[0]['source']['extension']['notes'].append('changed')
        first.features[0]['segments'][0]['stop'] = 3
        later = self.query.viewDetail(1).sequence
        self.assertEqual(later.features[0]['source']['extension']['notes'], ['original'])
        self.assertEqual(later.features[0]['segments'], [{'start': 0, 'stop': 2}])
