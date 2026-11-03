"""Select a part from an annotated file and preserve its source identity."""
from contextlib import closing
from hashlib import sha256
from model.part.Annotation import SourceFile
from model.part.Sequence import PartSequence
from .AnnotatedFile import iterAnnotatedRecords
from .PartAnnotationMapping import buildPartSequence


def importPartSequence(filename, fileType, name, qualifierKey, start,
                       insertStart, insertStop, associated):
    formatName = fileType.lower()
    if formatName not in ('genbank', 'snapgene'):
        raise ValueError('Unsupported sequence format')
    with open(filename, 'rb') as stream:
        digest = sha256(stream.read()).hexdigest()
    source = SourceFile(uploadID=None, sha256=digest, format=formatName)
    with closing(iterAnnotatedRecords(filename, formatName)) as records:
        for parsed in records:
            for parentIndex, parent in enumerate(parsed.record.features):
                if name in parent.qualifiers.get(qualifierKey, []):
                    return buildPartSequence(
                        parsed.record, parentIndex, parsed.rawFeatures, source,
                        start=start, insertStart=insertStart, insertStop=insertStop,
                        associated=associated)
    return PartSequence()
