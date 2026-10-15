"""Synthetic ACGT-only fixtures; binary SnapGene packet layout follows installed Bio.SeqIO.SnapGeneIO."""
from pathlib import Path
from struct import pack
from xml.etree.ElementTree import Element, SubElement, tostring
from Bio import SeqIO
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord
from Bio.SeqFeature import SeqFeature, SimpleLocation, CompoundLocation, BeforePosition


def record(compound=False, reverse=False, uncertain=False):
    rec = SeqRecord(Seq('ACGT' * 30), id='synthetic', name='synthetic')
    rec.annotations['molecule_type'] = 'DNA'
    strand = -1 if reverse else 1
    parts = [SimpleLocation(0, 30, strand), SimpleLocation(50, 80, strand)]
    parent = CompoundLocation(list(reversed(parts)) if reverse else parts) if compound else SimpleLocation(0, 80, strand)
    rec.features = [SeqFeature(parent, type='misc_feature', qualifiers={'label': ['parent']}),
        SeqFeature(SimpleLocation(10,16,1), type='misc_feature', qualifiers={'label':['SD1'], 'note':['one','two']}),
        SeqFeature(SimpleLocation(14,22,-1), type='misc_feature', qualifiers={'gene':['SD2']}),
        SeqFeature(CompoundLocation([SimpleLocation(2,5,1),SimpleLocation(55,60,1)]), type='misc_feature', qualifiers={'product':['joined']}),
        SeqFeature(SimpleLocation(75,90,1), type='misc_feature', qualifiers={'note':['boundary']}),
        SeqFeature(SimpleLocation(BeforePosition(24),28,None) if uncertain else SimpleLocation(24,28,1), type='misc_feature')]
    return rec


def write_genbank(path, **options):
    SeqIO.write(record(**options), str(path), 'genbank')
    return Path(path)


def write_snapgene(path, **options):
    rec = record(**options)
    root = Element('Features')
    for feature in rec.features:
        quals = feature.qualifiers
        node = SubElement(root, 'Feature', type=feature.type, directionality='2' if feature.location.strand == -1 else '1')
        parts = feature.location.parts
        # SnapGene reader reverses negative-strand packet segments itself.
        for part in reversed(parts) if feature.location.strand == -1 else parts:
            SubElement(node, 'Segment', range=f'{int(part.start)+1}-{int(part.end)}')
        for key, values in quals.items():
            q = SubElement(node, 'Q', name=key)
            for value in values:
                SubElement(q, 'V', text=value)
    def packet(kind, data):
        return pack('>BI', kind, len(data)) + data
    Path(path).write_bytes(packet(9, pack('>8sHHH', b'SnapGene',1,1,1)) +
                           packet(0, b'\x00'+str(rec.seq).encode()) + packet(10,tostring(root)))
    return Path(path)
