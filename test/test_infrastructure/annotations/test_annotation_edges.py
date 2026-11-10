import tempfile
import unittest
from pathlib import Path
from struct import pack, unpack
from xml.etree.ElementTree import fromstring, tostring
from Bio import SeqIO
from Bio.SeqFeature import SeqFeature, SimpleLocation
from fixtures import write_snapgene, record
from model.part.SequenceFactory import PartSequenceFactory
from model.part.Sequence import PartSequence


class AnnotationEdgeTests(unittest.TestCase):
    def test_primer_packets_do_not_shift_raw_feature_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = write_snapgene(Path(temporary) / 'fixture.dna')
            raw = path.read_bytes()
            packets, cursor = [], 0
            def packet(kind, data):
                return pack('>BI', kind, len(data)) + data
            while cursor < len(raw):
                kind, size = unpack('>BI', raw[cursor:cursor + 5])
                data = raw[cursor + 5:cursor + 5 + size]
                if kind == 10:
                    xml = fromstring(data)
                    xml.findall('Feature')[2].set('directionality', '0')
                    data = tostring(xml)
                    packets.append(packet(5, b'<Primers><Primer name="synthetic-primer"><BindingSite location="31-34" boundStrand="0"/></Primer></Primers>'))
                packets.append(packet(kind, data))
                cursor += 5 + size
            path.write_bytes(b''.join(packets))
            seq = PartSequenceFactory.createFromSequenceFile(str(path), 'snapgene', 'parent')
            child = next(f for f in seq.features if f['label'] == 'SD2')
            self.assertEqual(child['status'], 'unverified')
            self.assertEqual(child['strand'], 0)
            self.assertEqual(child['source']['rawFormatMetadata']['directionality'], '0')
            self.assertTrue(any(f['label'] == 'synthetic-primer' for f in seq.features))

    def test_remote_and_out_of_source_locations_are_never_locally_verified(self):
        with tempfile.TemporaryDirectory() as temporary:
            rec = record()
            rec.features.append(SeqFeature(SimpleLocation(10, 16, 1, ref='REMOTE'), type='misc_feature', qualifiers={'label': ['remote-source']}))
            rec.features.append(SeqFeature(SimpleLocation(110, 150, 1), type='misc_feature', qualifiers={'label': ['out-of-source']}))
            path = Path(temporary) / 'remote.gb'
            SeqIO.write(rec, str(path), 'genbank')
            seq = PartSequenceFactory.createFromSequenceFile(str(path), 'genbank', 'parent')
            for label in ('remote-source', 'out-of-source'):
                child = next(f for f in seq.features if f['label'] == label)
                self.assertEqual(child['status'], 'unverified')
                self.assertEqual(child['segments'], [])
            self.assertIn('REMOTE', next(f for f in seq.features if f['label'] == 'remote-source')['source']['originalLocation'])

    def test_out_of_source_parent_is_rejected_before_local_mapping(self):
        with tempfile.TemporaryDirectory() as temporary:
            rec = record()
            rec.features[0].location = SimpleLocation(0, 150, 1)
            path = Path(temporary) / 'bounds.gb'
            SeqIO.write(rec, str(path), 'genbank')
            with self.assertRaisesRegex(ValueError, 'exceeds the source sequence'):
                PartSequenceFactory.createFromSequenceFile(str(path), 'genbank', 'parent')

    def test_legacy_duplicate_values_remain_independent_entries(self):
        data = {'sequence': 'ACGT', 'regions': [{'start': 0, 'stop': 2, 'text': 'legacy'}] * 2}
        first, second = PartSequence.fromDict(data), PartSequence.fromDict(data)
        self.assertEqual(first.features, second.features)
        self.assertEqual(len(first.features), 2)
        self.assertEqual(first.features[0], first.features[1])
        first.removeAnnotation(1, expectedFeature=second.features[1])
        self.assertEqual(first.features, [second.features[0]])
        self.assertEqual(len(second.features), 2)
