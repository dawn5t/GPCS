"""Declared annotation records shared by domain, import and query code.

These are JSON-shaped records, not a runtime validation framework. Existing
stored metadata (including unknown extension keys) remains lossless. New edits
are validated by PartSequence before any mutation.
"""
from typing import Literal, TypedDict


class FeatureSegment(TypedDict):
    start: int
    stop: int


class FeatureSource(TypedDict, total=False):
    format: str
    sha256: str
    uploadID: str | None
    recordID: str
    featureIndex: int
    originalLocation: str
    rawFormatMetadata: dict[str, object]


class SequenceFeature(TypedDict):
    id: str
    label: str
    type: str
    strand: int
    segments: list[FeatureSegment]
    coordinateSystem: str
    qualifiers: dict[str, list[str]]
    sequenceSha256: str
    status: Literal['imported', 'partial', 'unverified', 'stale']
    source: FeatureSource


class SourceFile(TypedDict, total=False):
    format: str
    sha256: str
    uploadID: str | None


class LegacyRegion(TypedDict):
    start: int
    stop: int
    text: str


class AnnotationSnapshot(TypedDict):
    sequence: str
    start: int | None
    insertStart: int
    insertStop: int | None
    regions: list[LegacyRegion]
    featuresVersion: int
    features: list[SequenceFeature]
    featureCoordinateSystem: str
    sequenceSha256: str
    sourceFiles: list[SourceFile]
