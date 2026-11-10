"""Select a part from an annotated file and preserve its source identity."""
from contextlib import closing
from hashlib import sha256
from copy import deepcopy
from .AnnotatedFile import iterAnnotatedRecords
from .PartAnnotationMapping import mapPartSequence, MappedSequence


def readPartSequence(filename, fileType, name, qualifierKey, associated) -> MappedSequence | None:
    formatName = fileType.lower()
    if formatName not in ('genbank', 'snapgene'):
        raise ValueError('Unsupported sequence format')
    with open(filename, 'rb') as stream:
        digest = sha256(stream.read()).hexdigest()
    source = dict(uploadID=None, sha256=digest, format=formatName)
    with closing(iterAnnotatedRecords(filename, formatName)) as records:
        for parsed in records:
            for parentIndex, parent in enumerate(parsed.record.features):
                if name in parent.qualifiers.get(qualifierKey, []):
                    return mapPartSequence(
                        parsed.record, parentIndex, parsed.rawFeatures, source,
                        associated=associated)
    return None


class UnsupportedSequenceData(ValueError):
    """A stored annotation document cannot be interpreted safely."""


def normalizeSequenceData(data: dict, sequence: str) -> dict:
    """Read old annotation records without changing the source document.

    Legacy binding digests are checked before removing redundant fields.
    Historical snapshots and source extensions remain intact.
    """
    version = data.get('featuresVersion', 1)
    if type(version) is not int or version != 1:
        raise UnsupportedSequenceData('Unsupported stored annotation version')
    result = deepcopy(data)
    features = result.get('features')
    if 'features' in result:
        if not isinstance(features, list):
            raise UnsupportedSequenceData('Stored features must be a list')
        digest = None
        for feature in features:
            if not isinstance(feature, dict):
                raise UnsupportedSequenceData('Stored feature must be a record')
            required = ('label', 'type', 'strand', 'segments', 'coordinateSystem',
                        'qualifiers', 'status', 'source')
            if any(key not in feature for key in required):
                raise UnsupportedSequenceData('Stored feature has missing fields')
            if (any(not isinstance(feature[key], str) for key in ('label', 'type', 'coordinateSystem'))
                    or type(feature['strand']) is not int or feature['strand'] not in (-1, 0, 1)
                    or feature['status'] not in ('imported', 'partial', 'unverified', 'stale')
                    or not isinstance(feature['source'], dict)
                    or not isinstance(feature['qualifiers'], dict)
                    or not isinstance(feature['segments'], list)):
                raise UnsupportedSequenceData('Stored feature has invalid fields')
            for key, values in feature['qualifiers'].items():
                if not isinstance(key, str) or not isinstance(values, list) or any(not isinstance(value, str) for value in values):
                    raise UnsupportedSequenceData('Stored qualifiers must contain text lists')
            for segment in feature['segments']:
                if (not isinstance(segment, dict)
                        or type(segment.get('start')) is not int
                        or type(segment.get('stop')) is not int
                        or segment['start'] < 0 or segment['stop'] <= segment['start']):
                    raise UnsupportedSequenceData('Stored feature has invalid coordinates')
            if 'sequenceSha256' in feature:
                if digest is None:
                    digest = sha256(sequence.encode('utf-8')).hexdigest()
                if feature['sequenceSha256'] != digest:
                    feature['status'] = 'stale'
                del feature['sequenceSha256']
            if (feature['status'] == 'imported'
                    and (not feature['segments'] or any(s['stop'] > len(sequence) for s in feature['segments']))):
                raise UnsupportedSequenceData('Stored feature exceeds its sequence')
            feature.pop('id', None)
    if 'features' not in result:
        regions = result.get('regions', [])
        if not isinstance(regions, list):
            raise UnsupportedSequenceData('Stored regions must be a list')
        for region in regions:
            if (not isinstance(region, dict)
                    or type(region.get('start')) is not int
                    or type(region.get('stop')) is not int
                    or not isinstance(region.get('text'), str)):
                raise UnsupportedSequenceData('Stored region must contain start, stop and text')
    for field in ('sourceFiles', 'annotationHistory'):
        if field in result and (not isinstance(result[field], list)
                                or any(not isinstance(item, dict) for item in result[field])):
            raise UnsupportedSequenceData('Stored annotation metadata must contain records')
    result.pop('featuresVersion', None)
    result.pop('sequenceSha256', None)
    return result
