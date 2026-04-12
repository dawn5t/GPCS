#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 16:29:24 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.part.Part import BasePart
from model.part.Functionality import PromoterFunctionality
from model.part.Sequence import PartSequence


class TestBasePart(unittest.TestCase):
    """
    The test cases for BasePart.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.functionality = PromoterFunctionality()
        self.sequence = PartSequence('ATCGATCG')
        self.references = ReferenceList()

    def tearDown(self) -> None:
        """Tear down test fixtures."""
        pass

    def test_base_part_creation_with_minimal_args(self):
        """Test creating a BasePart with minimal arguments."""
        part = BasePart(ID=1, functionality=self.functionality)
        self.assertEqual(part.ID, 1)
        self.assertEqual(part.functionality, self.functionality)
        self.assertEqual(part.name, '')
        self.assertEqual(part.note, '')
        self.assertIsInstance(part.sequence, PartSequence)
        self.assertIsInstance(part.references, ReferenceList)

    def test_base_part_creation_with_all_args(self):
        """Test creating a BasePart with all arguments."""
        part = BasePart(
            ID=2,
            functionality=self.functionality,
            name='test_part',
            note='A test part',
            sequence=self.sequence,
            references=self.references
        )
        self.assertEqual(part.ID, 2)
        self.assertEqual(part.functionality, self.functionality)
        self.assertEqual(part.name, 'test_part')
        self.assertEqual(part.note, 'A test part')
        self.assertEqual(part.sequence, self.sequence)
        self.assertEqual(part.references, self.references)

    def test_base_part_default_sequence(self):
        """Test that default sequence is an empty PartSequence."""
        part = BasePart(ID=3, functionality=self.functionality)
        self.assertIsInstance(part.sequence, PartSequence)
        self.assertEqual(len(part.sequence), 0)

    def test_base_part_default_references(self):
        """Test that default references is an empty ReferenceList."""
        part = BasePart(ID=4, functionality=self.functionality)
        self.assertIsInstance(part.references, ReferenceList)
        self.assertEqual(len(part.references), 0)

    def test_base_part_equality_same_object(self):
        """Test that identical parts are equal."""
        part1 = BasePart(
            ID=5,
            functionality=self.functionality,
            name='test',
            sequence=PartSequence('ATCG'),
            references=ReferenceList()
        )
        part2 = BasePart(
            ID=5,
            functionality=self.functionality,
            name='test',
            sequence=PartSequence('ATCG'),
            references=ReferenceList()
        )
        self.assertEqual(part1, part2)

    def test_base_part_inequality_different_name(self):
        """Test that parts with different names are not equal."""
        part1 = BasePart(
            ID=6,
            functionality=self.functionality,
            name='test1',
            sequence=PartSequence('ATCG'),
            references=ReferenceList()
        )
        part2 = BasePart(
            ID=6,
            functionality=self.functionality,
            name='test2',
            sequence=PartSequence('ATCG'),
            references=ReferenceList()
        )
        self.assertNotEqual(part1, part2)

    def test_base_part_inequality_different_sequence(self):
        """Test that parts with different sequences are not equal."""
        part1 = BasePart(
            ID=7,
            functionality=self.functionality,
            name='test',
            sequence=PartSequence('ATCG'),
            references=ReferenceList()
        )
        part2 = BasePart(
            ID=7,
            functionality=self.functionality,
            name='test',
            sequence=PartSequence('GCTA'),
            references=ReferenceList()
        )
        self.assertNotEqual(part1, part2)

    def test_base_part_inequality_different_class(self):
        """Test that parts compared to other classes are not equal."""
        part = BasePart(
            ID=8,
            functionality=self.functionality,
            name='test',
            sequence=PartSequence('ATCG'),
            references=ReferenceList()
        )
        self.assertNotEqual(part, "not a part")
        self.assertNotEqual(part, 123)
        self.assertNotEqual(part, None)


if __name__ == '__main__':
    unittest.main()
