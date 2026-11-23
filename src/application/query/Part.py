#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 12:14:22 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.Catalog import CatalogOptions
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.file.Annotations import UnsupportedSequenceData
from infrastructure.database.StaticResource import PartDB
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from copy import deepcopy
from typing import TypedDict
from model.part.PartRepository import BasePartRepository
from model.part.Property import RelativeProperty
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Query import BaseQuery
from .Result import BaseQueryResult, Measure, Reference


class PartsView(BaseQueryResult):
    """
    The class holding the view of genetic parts.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None, 
                 names: list[str] = None, functionalities: list[str] = None, 
                 sequences: list[str] = None, propertyDetails: list['PartView'] | None = None):
        """
        Initialize a PartView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        pagination : PaginationResult or NoneType, optional
            A PaginationResult object holding the result of pagination, or 
            None if the query failed.
            The default is None.
        IDs : list[int] or NoneType, optional
            A list of integers representing the identity of each part.
            The default is None, i.e. no matched part in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        functionalities : list[str] or NoneType, optional
            A list of strings representing the functionality of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        sequences : list[str] or NoneType, optional
            A list of strings representing the sequence of each part. 
            The length of the list equals to the length of **IDs**.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.pagination = pagination
        self.IDs = IDs
        self.names = names
        self.functionalities = functionalities
        self.sequences = sequences
        self.propertyDetails = propertyDetails or []

class PartPropertyView:
    """
    The container class holding the view of part properties.
    """
    def __init__(self, name: str, property: Measure, 
                 environment: list[Measure] = None, referenceID: int = None, 
                 calibrationID: int = None):
        """
        Initialize a PartPropertyView object.

        Parameters
        ----------
        name : str
            The name of the property.
        property : Measure
            A Measure object representing the physical property that 
            characterizes the property.
        environment : list[Measure] or NoneType, optional
            A list of Measure objects representing the environmental 
            conditions used to characterize the property, or None if no 
            associated environmental conditions.
            The default is None.
        referenceID : int or NoneType, optional
            An integer reresenting the reference part when the property is a 
            relative one, or None if the property is an absolute one.
            The default is None.
        calibrationID : int or NoneType, optional
            An integer indicating the identity of the calibration performed  
            to obtain the property, or None if no associated calibration.
            The default is None.

        Returns
        -------
        None.
        """
        self.name = name
        self.property = property
        self.environment = environment or list()
        self.referenceID = referenceID
        self.calibrationID = calibrationID

class PartRegion:
    """
    The container class holding the information about a region in a sequence 
    of a genetic part.
    """
    def __init__(self, start: int, stop: int, annotation: str):
        """
        Initialize a PartRegion object.

        Parameters
        ----------
        start : int
            The start position of the region.
        stop : int
            The stop position of the region
        annotation : str
            A text annotation for the region.

        Returns
        -------
        None.
        """
        self.start = start
        self.stop = stop
        self.annotation = annotation

class FeatureSegmentView(TypedDict):
    start: int
    stop: int


class FeatureView(TypedDict):
    label: str
    type: str
    strand: int
    segments: list[FeatureSegmentView]
    coordinateSystem: str
    qualifiers: dict[str, list[str]]
    status: str
    source: dict[str, object]


class SourceFileView(TypedDict, total=False):
    format: str
    sha256: str
    uploadID: str | None


class AnnotationSnapshotView(TypedDict, total=False):
    sequence: str
    start: int | None
    insertStart: int
    insertStop: int | None
    regions: list[dict[str, object]]
    features: list[FeatureView]
    featureCoordinateSystem: str
    sourceFiles: list[SourceFileView]


class PartSequenceView:
    """
    The container class holding the view of a part sequence.
    """
    def __init__(self, sequence: str, start: int = 0, insertStart: int = 0, 
                 insertStop: int = None, regions: list[PartRegion] = None, *,
                 features: list[FeatureView] | None = None,
                 featureCoordinateSystem: str = 'zero-based-half-open',
                 sourceFiles: list[SourceFileView] | None = None,
                 annotationHistory: list[AnnotationSnapshotView] | None = None):
        """
        Initialize a PartSequenceView object.

        Parameters
        ----------
        sequence : str
            The complete sequence of the part.
        start : int, optional
            The conventional start site (+1 position) along the sequence.
            The default is 0, i.e. the first character in the sequence.
        insertStart : int, optional
            The start position of insert fragment along the sequence, or 
            None if the insert begins at the first character in the sequence.
            The default is None.
        insertStop : int or NoneType, optional
            The stop position of insert fragment along the sequence, or 
            None if the insert ends at the last character in the sequence.
            The default is None.
        regions: list[PartRegion] or NoneType, optional
            A list of PartRegion objects containing the annotation of 
            subsequences (i.e. regions) of the part, or None if no associated 
            annotation about its regions.
            The default is None.

        features : list[dict] or NoneType, optional
            Sequence annotations; omitted for lightweight catalog views.
        featureCoordinateSystem : str, optional
            Coordinate convention used by features.
        sourceFiles : list[dict] or NoneType, optional
            Source file metadata; omitted for lightweight catalog views.
        annotationHistory : list[dict] or NoneType, optional
            Previous annotation snapshots, for Core consumers only.

        Notes
        -----
        Annotation collections are owned by this view.
        Omitted collections are independent empty lists for each instance.

        Returns
        -------
        None.
        """
        self.sequence = sequence
        self.start = start
        self.insertStart = insertStart
        self.insertStop = insertStop
        self.regions = regions
        self.features = deepcopy(features) if features is not None else []
        self.featureCoordinateSystem = featureCoordinateSystem
        self.sourceFiles = deepcopy(sourceFiles) if sourceFiles is not None else []
        self.annotationHistory = deepcopy(annotationHistory) if annotationHistory is not None else []
        
class PartView(BaseQueryResult):
    """
    The class holding the view of a single genetic part.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', note: str = '', 
                 functionality: str = '', sequence: PartSequenceView = None, 
                 properties: list[PartPropertyView] = None, 
                 references: list[Reference] = None):
        """
        Initialize a PartView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the part.
            The default is 0.
        name : str, optional
            A string representing the name of the part. 
            The default is an empty string.
        note : str, optional
            A string representing the text note of the part. 
            The default is an empty string.
        functionality : str, optional
            A string representing the functionality of the part. 
            The default is an empty string.
        sequence : PartSequenceView or NoneType, optional
            A PartSequenceView object representing the sequence of the part, 
            or None if no associated sequence.
            The default is None.
        properties : list[PartPropertyView] or NoneType, optional
            A list of PartPropertyView objects containing the properties 
            of the part, or None if no associated property.
            The default is None.
        references : list[Reference] or NoneType, optional
            A list of Reference objects containing the references to the part, 
            or None if no associated references.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.ID = ID
        self.name = name
        self.note = note
        self.functionality = functionality
        self.sequence = sequence
        self.properties = properties
        self.references = references

class PartQuery(BaseQuery):
    """
    The service class for querying genetic parts.
    """
    def __init__(self, config: BaseServiceConfig = None, *, repository: BasePartRepository | None = None):
        """
        Initialize a PartQuery object.

        Parameters
        ----------
        config : BaseServiceConfig, optional
            An instance of the service configuration.
            The default is None, i.e. use the default configuration.

        Returns
        -------
        None.
        """
        super().__init__(config)
        self.repository = repository or BasePartRepository(PartDB(self.config.staticResource))
    
    def exists(self, ID: int) -> bool:
        """
        Overrides BaseQuery.exists().
        """
        return self.repository.exists(ID)
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None,
             catalog: CatalogOptions | None = None) -> PartsView:
        """
        Overrides BaseQuery.view().

        Catalog criteria and ordering apply before pagination.
        None preserves the existing filter and ordering behavior.
        """
        if pagination is None:
            pagination = PaginationOption()
        
        if filters is not None:
            filters = self._parseFilters(filters)
        
        preview = self.repository.preview(filters, pagination.start(),
                                          pagination.size, catalog=catalog)
        
        paginationResult = \
            PaginationResult.fromOptionAndResult(pagination, preview.IDs, 
                                                 preview.totalCount)
        return PartsView(True, pagination = paginationResult, 
                         IDs = preview.IDs, names = preview.names,  
                         functionalities = preview.functionalities, 
                         sequences = preview.sequences,
                         propertyDetails = [self._propertyDetail(part)
                                            for part in preview.parts])
    
    def viewByProperty(self, propertyFilters: list[QueryFilter], 
                       basicFilters: list[QueryFilter] = None, 
                       pagination: PaginationOption = None,
                       catalog: CatalogOptions | None = None) -> PartsView:
        """
        Overrides BaseQuery.view().

        Catalog criteria and ordering apply before pagination.
        None preserves the existing filter and ordering behavior.
        """
        if pagination is None:
            pagination = PaginationOption()
        
        propertyFilter = CompoundValueFilterFactory.createFromFilters(
                                        [(X.name, X.operator, X.value) 
                                         for X in propertyFilters])
        basicFilter = self._parseFilters(basicFilters)
        preview = self.repository.previewByProperty(propertyFilter, basicFilter,
                                                     pagination.start(), pagination.size,
                                                     catalog=catalog)

        paginationResult = \
            PaginationResult.fromOptionAndResult(pagination, preview.IDs, 
                                                 preview.totalCount)
        return PartsView(True, pagination = paginationResult, 
                         IDs = preview.IDs, names = preview.names,  
                         functionalities = preview.functionalities, 
                         sequences = preview.sequences,
                         propertyDetails = [self._propertyDetail(part)
                                            for part in preview.parts])
    
    @staticmethod
    def _properties(part, name=None):
        """Preserve measurement order for both detail and catalog defaults."""
        return [PartPropertyView(
                    collection.name, property=Measure.fromModel(prop.value),
                    environment=[Measure.fromModel(item) for item in environment.conditions],
                    referenceID=prop.referenceID if isinstance(prop, RelativeProperty) else None,
                    calibrationID=prop.calibrationID)
                for model in part.functionality.models
                for collection in model.getAllProperties()
                if name is None or collection.name == name
                for environment, props in collection.items()
                for prop in props]

    @classmethod
    def _propertyDetail(cls, part):
        # Full sequence supports default selection. All property kinds are
        # available from the page entities without loading detail annotations.
        return PartView(successful=True, ID=part.ID, name=part.name,
                        sequence=PartSequenceView(str(part.sequence)),
                        properties=cls._properties(part))

    def viewDetail(self, ID: int) -> PartView:
        """
        Overrides BaseQuery.viewDetail().
        """
        result = PartView()
        if not self.repository.exists(ID):
            result.setItemNotFound(ID, 'Part')
            return result
        
        part = self.repository.retrieveByID(ID)
        result.ID = ID
        result.name = part.name
        result.note = part.note
        result.functionality = part.functionality.name
        result.properties = self._properties(part)
        result.sequence = \
            PartSequenceView(str(part.sequence), 
                             start = part.sequence.start, 
                             insertStart = part.sequence.insertStart, 
                             insertStop = len(part.sequence) 
                                          if part.sequence.insertStop is None 
                                          else part.sequence.insertStop, 
                             regions = [PartRegion(X.start, X.stop, X.text)
                                        for X in part.sequence.regions],
                             features = [FeatureView(
                                 label=f['label'], type=f['type'], strand=f['strand'],
                                 segments=[FeatureSegmentView(start=s['start'], stop=s['stop'])
                                           for s in f['segments']],
                                 coordinateSystem=f['coordinateSystem'], qualifiers=f['qualifiers'],
                                 status=f['status'], source=f['source'])
                                 for f in part.sequence.features],
                             featureCoordinateSystem = part.sequence.featureCoordinateSystem,
                             sourceFiles = [SourceFileView(**source) for source in part.sequence.sourceFiles],
                             annotationHistory = [AnnotationSnapshotView(**snapshot)
                                                  for snapshot in part.sequence.annotationHistory])
        result.references = self._resolveReferences(part.references)
        
        result.setSuccessful()
        return result
    
    def viewProperties(self, ID: int) -> list[str]:
        """
        View the properties in the functionality associated with a part.

        Parameters
        ----------
        ID : int
            The identity of a genetic part to view.

        Returns
        -------
        list[str]
            A list of strings representing the names of all properties in 
            the functionality associated with a part.
        """
        part = self.repository.retrieveByID(ID)
        return sorted(set(Y 
                          for X in part.functionality.models
                          for Y in X.getAllPropertyNames()))
