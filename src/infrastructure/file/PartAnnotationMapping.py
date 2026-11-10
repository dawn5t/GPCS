"""Convert parsed source features to the selected part's local coordinates."""
from copy import deepcopy
from typing import TypedDict
from Bio.SeqFeature import ExactPosition
from Bio.SeqRecord import SeqRecord


class MappedSequence(TypedDict):
    sequence: str
    features: list[dict[str, object]]
    sourceFiles: list[dict[str, object]]


def mapPartSequence(record: SeqRecord, parentIndex: int,
                      rawFeatures: list[dict[str, object]], source: dict[str, object],
                      *, associated: bool) -> MappedSequence:
    """Map external records to plain local annotation data.

    Parent extraction order defines zero-based, half-open local coordinates.
    Raw metadata remains indexed by the original parsed feature order.
    """
    parent = record.features[parentIndex]
    digest, formatName = source['sha256'], source['format']
    if parent.location is None:
        raise ValueError('Selected parent has no location')
    for part in parent.location.parts:
        if part.ref or part.ref_db:
            raise ValueError('Selected parent references an external sequence')
        if int(part.start) < 0 or int(part.end) > len(record.seq):
            raise ValueError('Selected parent exceeds the source sequence')
    sequence = MappedSequence(sequence=str(parent.extract(record.seq)),
                              features=[], sourceFiles=[dict(source)])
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
                            localSegments.append(dict(start=min(run), stop=max(run)+1))
                        run, previous, delta = [], None, None
                        continue
                    local = locals_[0]
                    mappedCount += 1
                    orientation = orientations[local]
                    strands.add(part.strand * orientation if part.strand in (-1, 1) and orientation in (-1, 1) else 0)
                    step = None if previous is None else local - previous
                    if previous is not None and (abs(step) != 1 or delta is not None and step != delta):
                        localSegments.append(dict(start=min(run), stop=max(run)+1))
                        run, delta = [], None
                    if run and step is not None:
                        delta = step
                    run.append(local)
                    previous = local
                if run:
                    localSegments.append(dict(start=min(run), stop=max(run)+1))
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
        sequence['features'].append(dict(label=label,
            type=feature.type, strand=strand, segments=localSegments,
            coordinateSystem='zero-based-half-open',
            qualifiers=qualifiers,
            status=status, source=dict(sha256=digest, format=formatName,
                recordID=record.id, featureIndex=index,
                originalLocation=original, rawFormatMetadata=deepcopy(raw), uploadID=source.get('uploadID'))))
    return sequence
