"""Read annotated records while preserving format-specific feature metadata."""
from collections.abc import Generator
from dataclasses import dataclass
from io import BytesIO
from struct import unpack
from xml.etree.ElementTree import fromstring
from Bio import SeqIO
from Bio.SeqRecord import SeqRecord


@dataclass
class AnnotatedRecord:
    record: SeqRecord
    rawFeatures: list[dict[str, object]]


def iterAnnotatedRecords(filename: str, formatName: str) -> Generator[AnnotatedRecord, None, None]:
    """Yield records in file order. Callers must close on early termination.

    formatName is a validated SeqIO format (genbank or snapgene). Raw SnapGene
    entries follow parsed feature order, including filtered primer packets.
    """
    rawFeatures = []
    if formatName == 'snapgene':
        packets = []
        with open(filename, 'rb') as binary:
            while header := binary.read(5):
                kind, size = unpack('>BI', header)
                data = binary.read(size)
                packets.append((kind, header, data))
        preamble = b''.join(header + data for kind, header, data in packets if kind in (9, 0))
        for kind, header, data in packets:
            if kind == 10:
                rawFeatures.extend(dict(directionality=node.get('directionality', '1'),
                    segments=[dict(segment.attrib) for segment in node.findall('Segment')])
                    for node in fromstring(data).findall('Feature'))
            elif kind == 5:
                # Primer packets also append features. Let the same parser apply
                # its binding-site filters, so raw metadata stays in exact order.
                primers = SeqIO.read(BytesIO(preamble + header + data), 'snapgene')
                rawFeatures.extend({} for _ in primers.features)
    mode = 'rb' if formatName == 'snapgene' else 'r'
    with open(filename, mode) as stream:
        for record in SeqIO.parse(stream, formatName):
            yield AnnotatedRecord(record, rawFeatures)
