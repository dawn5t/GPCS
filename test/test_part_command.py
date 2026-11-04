"""Part command position updates through real, disposable repositories."""
import tempfile
import unittest

from application.command.Part import PartCommand
from infrastructure.config.Service import BaseServiceConfig
from model.part.Functionality import BaseFunctionality
from model.part.Part import BasePart
from model.part.Sequence import PartSequence


class PartCommandUpdateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.command = PartCommand(BaseServiceConfig(staticResourcePath=temporary.name))
        sequence = PartSequence('AACCGGTT', start=3, insertStart=1, insertStop=7)
        sequence.annotate(1, 3, 'Existing annotation')
        self.command.repository.deposit(BasePart(1, BaseFunctionality(),
                                                name='Synthetic part', sequence=sequence))

    def update(self, metadata):
        result = self.command.update(1, metadata)
        self.assertTrue(result.successful, result.message)
        return self.command.repository.retrieveByID(1)

    def assertPositions(self, part, expected):
        self.assertEqual((part.sequence.start, part.sequence.insertStart,
                          part.sequence.insertStop), expected)

    def test_start_can_be_set_to_zero_without_changing_insert_positions(self):
        self.assertPositions(self.update({4: 0}), (0, 1, 7))

    def test_insert_start_can_be_set_to_zero_without_changing_other_positions(self):
        self.assertPositions(self.update({5: 0}), (3, 0, 7))

    def test_insert_stop_changes_without_changing_other_positions(self):
        self.assertPositions(self.update({6: 4}), (3, 1, 4))

    def test_positions_can_be_updated_together(self):
        self.assertPositions(self.update({4: 4, 5: 2, 6: 6}), (4, 2, 6))

    def test_omitted_positions_and_annotations_remain_when_renaming(self):
        part = self.update({1: 'Renamed synthetic part'})
        self.assertPositions(part, (3, 1, 7))
        self.assertEqual(part.name, 'Renamed synthetic part')
        self.assertEqual(part.sequence.features[0]['label'], 'Existing annotation')
        self.assertEqual(part.sequence.features[0]['status'], 'imported')
        self.assertEqual(part.sequence.annotationHistory, [])

    def test_explicit_none_clears_start_and_insert_stop(self):
        self.assertPositions(self.update({4: None, 6: None}), (None, 1, None))

    def test_sequence_and_positions_update_with_annotation_history_preserved(self):
        part = self.update({3: 'ACGTACGT', 4: 0, 5: 0, 6: None})
        self.assertPositions(part, (0, 0, None))
        self.assertEqual(part.sequence.sequence, 'ACGTACGT')
        self.assertEqual(part.sequence.features[0]['status'], 'stale')
        self.assertEqual(part.sequence.annotationHistory[-1]['sequence'], 'AACCGGTT')
        self.assertEqual(part.sequence.annotationHistory[-1]['start'], 3)

    def test_identical_sequence_does_not_invalidate_annotations(self):
        part = self.update({3: 'AACCGGTT', 4: 0})
        self.assertPositions(part, (0, 1, 7))
        self.assertEqual(part.sequence.features[0]['status'], 'imported')
        self.assertEqual(part.sequence.annotationHistory, [])


if __name__ == '__main__':
    unittest.main()
