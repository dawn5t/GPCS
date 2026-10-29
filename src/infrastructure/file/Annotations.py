"""Lossless imported feature metadata; all modern coordinates are zero based half open."""
from hashlib import sha256
from uuid import uuid4
from Bio import SeqIO
from Bio.SeqFeature import ExactPosition
from model.part.Annotation import FeatureSegment, FeatureSource, SequenceFeature, SourceFile


def importPartSequence(filename, fileType, name, qualifierKey, start,
                       insertStart, insertStop, associated):
    from model.part.Sequence import PartSequence
    formatName = fileType.lower()
    if formatName not in ('genbank', 'snapgene'):
        raise ValueError('Unsupported sequence format')
    with open(filename, 'rb') as stream:
        digest = sha256(stream.read()).hexdigest()
    rawFeatures = []
    if formatName == 'snapgene':
        from io import BytesIO
        from struct import unpack
        from xml.etree.ElementTree import fromstring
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
            for parentIndex, parent in enumerate(record.features):
                if name not in parent.qualifiers.get(qualifierKey, []):
                    continue
                if parent.location is None:
                    raise ValueError('Selected parent has no location')
                for part in parent.location.parts:
                    if part.ref or part.ref_db:
                        raise ValueError('Selected parent references an external sequence')
                    if int(part.start) < 0 or int(part.end) > len(record.seq):
                        raise ValueError('Selected parent exceeds the source sequence')
                sequence = PartSequence(str(parent.extract(record.seq)), start,
                                        insertStart, insertStop)
                sequence.sourceFiles = [SourceFile(uploadID=None, sha256=digest, format=formatName)]
                if not associated:
                    return sequence
                # Biopython iteration follows the exact extraction order, including
                # reverse and compound locations. Never fill gaps between joins.
                mapping = {}
                orientations = {}
                offset = 0
                for part in parent.location.parts:
                    for position in part:
                        mapping.setdefault(position, []).append(offset)
                        orientations[offset] = part.strand
                        offset += 1
                parentKnown = not rawFeatures or parentIndex >= len(rawFeatures) or rawFeatures[parentIndex].get('directionality', '1') in ('1', '2')
                parentExact = parentKnown and all(isinstance(x.start, ExactPosition) and
                                  isinstance(x.end, ExactPosition)
                                  for x in parent.location.parts)
                for index, feature in enumerate(record.features):
                    if feature is parent:
                        continue
                    location = feature.location
                    original = str(location)
                    raw = rawFeatures[index] if index < len(rawFeatures) else {}
                    childKnown = not raw or raw['directionality'] in ('1', '2')
                    uncertainLocation = False
                    localSegments = []
                    mappedCount = 0
                    expectedCount = 0
                    strands = set()
                    exact = parentExact
                    if location is not None:
                        for part in location.parts:
                            if part.ref or part.ref_db:
                                exact = False
                                uncertainLocation = True
                                continue
                            try:
                                if int(part.start) < 0 or int(part.end) > len(record.seq):
                                    exact = False
                                    uncertainLocation = True
                                    continue
                                expectedCount += len(part)
                                partPositions = list(part)
                            except (TypeError, ValueError):
                                exact = False
                                uncertainLocation = True
                                continue
                            exact &= isinstance(part.start, ExactPosition) and isinstance(part.end, ExactPosition)
                            run = []
                            previous = None
                            delta = None
                            for position in partPositions:
                                locals_ = mapping.get(position, [])
                                if len(locals_) != 1:
                                    exact = False
                                if not locals_:
                                    if run:
                                        localSegments.append(FeatureSegment(start=min(run), stop=max(run)+1))
                                    run, previous, delta = [], None, None
                                    continue
                                local = locals_[0]
                                mappedCount += 1
                                orientation = orientations[local]
                                strands.add(part.strand * orientation if part.strand in (-1, 1) and orientation in (-1, 1) else 0)
                                step = None if previous is None else local - previous
                                if previous is not None and (abs(step) != 1 or delta is not None and step != delta):
                                    localSegments.append(FeatureSegment(start=min(run), stop=max(run)+1))
                                    run, delta = [], None
                                if run and step is not None:
                                    delta = step
                                run.append(local)
                                previous = local
                            if run:
                                localSegments.append(FeatureSegment(start=min(run), stop=max(run)+1))
                    # Unlocated features retain original metadata as unverified.
                    if location is not None and mappedCount == 0 and not uncertainLocation:
                        continue
                    strand = next(iter(strands)) if len(strands) == 1 and childKnown and parentKnown else 0
                    status = ('unverified' if uncertainLocation else
                              'partial' if mappedCount < expectedCount else
                              'imported' if exact and strand != 0 and location is not None else 'unverified')
                    qualifiers = {key: list(value) if isinstance(value, list) else [value]
                                  for key, value in feature.qualifiers.items()}
                    label = next((str(qualifiers[key][0]) for key in
                                  ('label', 'gene', 'product', 'note')
                                  if qualifiers.get(key)), feature.type)
                    sequence.features.append(SequenceFeature(id=str(uuid4()), label=label,
                        type=feature.type, strand=strand, segments=localSegments,
                        coordinateSystem=sequence.featureCoordinateSystem,
                        qualifiers=qualifiers, sequenceSha256=sequence.sequenceSha256,
                        status=status, source=FeatureSource(sha256=digest, format=formatName,
                            recordID=record.id, featureIndex=index,
                            originalLocation=original, rawFormatMetadata=raw, uploadID=None)))
                return sequence
    return PartSequence()
