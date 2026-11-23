#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 19:31:44 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from dataclasses import dataclass

from model.Catalog import CatalogOptions
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import ExperimentDB, ContextDB
from model.context.ContextRepository import BaseContextRepository
from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from infrastructure.filter.ValueFilterFactory import CompoundValueFilterFactory
from model.experiment.ExperimentRepository import BaseExperimentRepository
from .ExperimentSearch import ExperimentCondition, ExperimentSearchPage, ExperimentSearchItem, searchExperiments
from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable
from infrastructure.relationship.Index import RelationshipNotFound
from infrastructure.relationship.Association import experimentSummariesSnapshot
from infrastructure.database.ExperimentMetadata import readSourceName
from .Filter import QueryFilter
from .Pagination import PaginationOption, PaginationResult
from .Query import BaseQuery
from .Result import BaseQueryResult, Measure, Reference


class ExperimentsView(BaseQueryResult):
    """
    The class holding the view of experimental datasets.
    """
    def __init__(self, successful = False, message = '', 
                 pagination: PaginationResult = None, IDs: list[int] = None, 
                 names: list[str] = None, dates: list[str] = None, 
                 authors: list[str] = None, recordCounts: list[int] = None):
        """
        Initialize an ExperimentView object.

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
            A list of integers representing the identity of each experiment.
            The default is None, i.e. no matched experiment in the database.
        names : list[str] or NoneType, optional
            A list of strings representing the name of each experiment. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        dates : list[str] or NoneType, optional
            A list of strings representing the date of each experiment. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        authors : list[str] or NoneType, optional
            A list of strings representing the author of each experiment. 
            The length of the list equals to the length of **IDs**.
            The default is None.
        recordCounts : list[int] or NoneType, optional
            A list of integers representing the number of records in each 
            experiment. The length of the list equals to the length of **IDs**.
            The default is None.

        Returns
        -------
        None.
        """
        super().__init__(successful = successful, message = message)
        self.pagination = pagination
        self.IDs = IDs
        self.names = names
        self.dates = dates
        self.authors = authors
        self.recordCounts = recordCounts

class RecordView(BaseQueryResult):
    """
    The class holding the view of a record in an experimental dataset.
    """
    def __init__(self, ID: str, measure: Measure, sampleID: str = '', 
                 contextID: int = None, partIDs: list[int] = None, 
                 environment: list[Measure] = None):
        """
        Initialize a RecordView object.

        Parameters
        ----------
        ID : str
            The identity of a record in the dataset.
        measure: Measure
            The measured quantity.
        sampleID : str, optional
            The identity of the sample associated with the record.
            The default is an empty string.
        contextID : int or NoneType, optional
            The identity of the genetic context associated with the record, 
            or NoneType if no known genetic context.
            The default is None.
        partIDs : list[int] or NoneType, optional
            The identity of the genetic parts associated with the record, 
            or NoneType if no known genetic parts.
            The default is None.
        environment : list[Measure] or NoneType, optional
            A list of Measure objects representing the environmental 
            conditions under which the measurement was taken, or None if no 
            associated environmental conditions.
            The default is None.

        Returns
        -------
        None.
        """
        self.ID = ID
        self.measure = measure
        self.sampleID = sampleID
        self.contextID = contextID
        self.partIDs = partIDs
        self.environment = environment
        
class ExperimentView(BaseQueryResult):
    """
    The class holding the view of a single experimental dataset.
    """
    def __init__(self, successful: bool = False, message: str = '', 
                 ID: int = 0, name: str = '', date: str = '', 
                 author: str = '', globalEnvironment: list[Measure] = None, 
                 methodID: int = None, records: list[RecordView] = None, 
                 references: list[Reference] = None):
        """
        Initialize an ExperimentView object.

        Parameters
        ----------
        successful : bool, optional
            Whether the query succeeded.
            The default is False.
        message : str, optional
            A string containing additional information about the query.
            The default is an empty string.
        ID : int, optional
            An integer representing the identity of the experiment.
            The default is 0.
        name : str, optional
            A string representing the name of the experiment. 
            The default is an empty string.
        date : str, optional
            A string representing the date of the experiment. 
            The default is an empty string.
        author : str, optional
            A string representing the author of the experiment. 
            The default is an empty string.
        globalEnvironment : list[Measure] or NoneType, optional
            A list of Measure objects representing the global environmental 
            conditions under which the experiment was performed, or None if no 
            associated global conditions.
            The default is None.
        methodID : int or NoneType, optional
            An integer representing the method associated with the experiment, 
            or None if no associated method.
            The default is None.
        records : list[RecordView] or NoneType, optional
            A list of RecordView objects containing the records in the dataset,
            or None if no associated record.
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
        self.date = date
        self.author = author
        self.globalEnvironment = globalEnvironment
        self.methodID = methodID
        self.records = records
        self.references = references

@dataclass
class ExperimentSummary:
    ID: int
    name: str
    recordCount: int


@dataclass
class ExperimentSummaries:
    generation: str
    items: list[ExperimentSummary]


class ExperimentQuery(BaseQuery):
    """
    The service class for querying experimental datasets.
    """
    def __init__(self, config: BaseServiceConfig = None, *, repository: BaseExperimentRepository | None = None):
        """
        Initialize an ExperimentQuery object.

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
        self.repository = repository or BaseExperimentRepository(ExperimentDB(self.config.staticResource))

    def summaries(self, IDs: list[int]) -> ExperimentSummaries:
        """Check current source accessibility without loading experiment records."""
        if not isinstance(IDs, list) or not 1 <= len(IDs) <= 50 or any(type(ID) is not int or ID <= 0 for ID in IDs):
            raise ValueError('Expected 1 through 50 positive experiment IDs.')
        identities = sorted(set(IDs))
        index = RelationshipIndex(self.config.staticResource)
        with experimentSummariesSnapshot(index, identities) as (generation, indexedRows):
            try:
                indexed = {row.ID: row for row in indexedRows}
                metadata = self.repository.database.metadataEntries()
                items = []
                for ID in identities:
                    if ID not in indexed:
                        raise RelationshipNotFound(f'Experiment {ID} was not found.')
                    sourceName = readSourceName(self.repository.database.dataDirectory(ID))
                    if sourceName is None:
                        raise RelationshipIndexUnavailable('Experiment source no longer exists.')
                    entry = metadata.get(ID)
                    if entry is None or sourceName != indexed[ID].name or entry.get('name') != sourceName:
                        raise RelationshipIndexUnavailable('Experiment source metadata changed.')
                    count = entry.get('recordCount')
                    if type(count) is not int or count < 0 or count != indexed[ID].recordCount:
                        raise RelationshipIndexUnavailable('Experiment record count requires an index rebuild.')
                    items.append(ExperimentSummary(ID, sourceName, count))
                return ExperimentSummaries(generation, items)
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise RelationshipIndexUnavailable('Experiment summaries are unavailable; rebuild explicitly.') from error
    
    def search(self, hosts: list[str] | None = None,
               conditions: list[ExperimentCondition] | None = None,
               pageSize: int = 20, cursor: str | None = None, *,
               checkConditionFields: bool = False) -> ExperimentSearchPage:
        """Search one authorized dataset with same-record evidence and stable pagination."""
        contexts = BaseContextRepository(ContextDB(self.config.staticResource))

        def verify(item: ExperimentSearchItem) -> None:
            if not self.repository.exists(item.experimentId):
                raise RelationshipIndexUnavailable("Experiment source changed; rebuild the index.")
            source = self.repository.retrieveByID(item.experimentId)
            if source.name != item.name or source.methodID != item.methodId:
                raise RelationshipIndexUnavailable("Experiment metadata changed; rebuild the index.")
            records = {record.ID: record for record in source.records}
            for recordID in item.recordIds:
                if sum(record.ID == recordID for record in source.records) != 1:
                    raise RelationshipIndexUnavailable("Experiment record changed; rebuild the index.")
            for recordID in item.recordIds:
                record = records[recordID]
                actualContext = record.gene.contextID if record.gene else None
                if actualContext is not None and not contexts.exists(actualContext):
                    actualContext = None
                if ([] if actualContext is None else [actualContext]) != item.contextIds:
                    raise RelationshipIndexUnavailable("Experiment context changed; rebuild the index.")
            for evidence in item.conditions:
                record = records.get(evidence.recordId)
                if evidence.scope == 'experiment' and record is not None:
                    if any(value.name.casefold() == evidence.name.casefold() for value in record.environment):
                        raise RelationshipIndexUnavailable("Experiment effective condition changed; rebuild the index.")
                if evidence.scope == 'context':
                    contextID = record.gene.contextID if record and record.gene else None
                    if contextID not in item.contextIds or not contexts.exists(contextID):
                        raise RelationshipIndexUnavailable("Experiment context changed; rebuild the index.")
                    if contexts.retrieveByID(contextID).host != evidence.value:
                        raise RelationshipIndexUnavailable("Experiment host changed; rebuild the index.")
                else:
                    environment = source.globalEnvironment if evidence.scope == 'experiment' else record.environment
                    if not any(value.name == evidence.name and value.value.value == evidence.value
                               and str(value.unit) == evidence.unit for value in environment):
                        raise RelationshipIndexUnavailable("Experiment condition changed; rebuild the index.")

        return searchExperiments(RelationshipIndex(self.config.staticResource),
                                 hosts or [], conditions or [], pageSize, cursor, verify,
                                 checkConditionFields=checkConditionFields)

    def exists(self, ID: int) -> bool:
        """
        Overrides BaseQuery.exists().
        """
        return self.repository.exists(ID)
    
    def view(self, filters: list[QueryFilter] = None, 
             pagination: PaginationOption = None,
             catalog: CatalogOptions | None = None) -> ExperimentsView:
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
        
        totalCount = preview.totalCount
        paginationResult = PaginationResult(
            pageCount=(totalCount + pagination.size - 1) // pagination.size,
            pageIndex=pagination.index, itemCount=totalCount,
            start=pagination.start(), stop=pagination.start() + len(preview.IDs))
        return ExperimentsView(True, pagination = paginationResult, 
                               IDs = preview.IDs, names = preview.names, 
                               dates = preview.dates, 
                               authors = preview.authors, 
                               recordCounts = preview.recordCounts)
    
    def viewByEnvironment(self, environmentFilters: list[QueryFilter], 
                          basicFilters: list[QueryFilter] = None, 
                          pagination: PaginationOption = None,
                          catalog: CatalogOptions | None = None) \
                         -> ExperimentsView:
        """
        View the experimental datasets with specified conditions.

        Parameters
        ----------
        environmentFilters : list[QueryFilter]
            A list of QueryFilter objects specifying the filtering criteria to 
            apply to environmental conditions associated with each dataset.
        basicFilters : list[QueryFilter] or NoneType, optional
            A list of QueryFilter objects specifying the basic filtering 
            criteria to apply, or None if no filtering.
            The default is None.
        pagination: PaginationOption or NoneType, optional
            A PaginationOption object specifying the partial result to show, 
            or None if the default pagination shall be use.
            The default is None.
        
        catalog : CatalogOptions or None, optional
            Additional criteria and ordering applied before pagination.
            None preserves the existing filter and ordering behavior.

        Returns
        -------
        BaseQueryResult
            A BaseQueryResult representing a view of the specified items.
        """
        if pagination is None:
            pagination = PaginationOption()
        
        environmentFilter = \
            CompoundValueFilterFactory.createFromFilters(
                                        [(X.name, X.operator, X.value) 
                                         for X in environmentFilters])
        basicFilter = self._parseFilters(basicFilters)
        preview = self.repository.previewByEnvironment(
            environmentFilter, basicFilter, pagination.start(), pagination.size,
            catalog=catalog)
        paginationResult = PaginationResult.fromOptionAndResult(
            pagination, preview.IDs, preview.totalCount)
        return ExperimentsView(True, pagination = paginationResult, 
                               IDs = preview.IDs, names = preview.names, 
                               dates = preview.dates, 
                               authors = preview.authors, 
                               recordCounts = preview.recordCounts)
    
    def viewDetail(self, ID: int) -> ExperimentView:
        """
        Overrides BaseQuery.viewDetail().
        """
        result = ExperimentView()
        if not self.repository.exists(ID):
            result.setItemNotFound(ID, 'Experiment')
            return result
        
        experiment = self.repository.retrieveByID(ID)
        return self.projectDetail(experiment, experiment.getRecords())

    def projectDetail(self, experiment: BaseExperiment, measurements: list[BaseMeasurement]) -> ExperimentView:
        """Project the experiment metadata and the caller's selected source measurements."""
        result = ExperimentView()
        result.ID = experiment.ID
        result.name = experiment.name
        result.date = str(experiment.date)
        result.author = experiment.author
        result.globalEnvironment = [Measure.fromModel(X) 
                                     for X in experiment.globalEnvironment]
        result.records = [RecordView(X.ID, Measure.fromModel(X.result), 
                                     sampleID = X.sampleID, 
                                     contextID = None if X.gene is None 
                                                 else X.gene.contextID, 
                                     partIDs = [] if X.gene is None 
                                               else sorted(X.gene.partIDs),
                                     environment = [Measure.fromModel(Y) 
                                                    for Y in X.environment]) 
                          for X in measurements]
        result.methodID = experiment.methodID
        result.references = self._resolveReferences(experiment.references)
        
        result.setSuccessful()
        return result
    
    def viewMeasures(self, ID: int) -> list[str]:
        """
        View the measures in an experiment.

        Parameters
        ----------
        ID : int
            The identity of an experiment to view.

        Returns
        -------
        list[str]
            A list of strings representing the unique names for all measured 
            values in the experiment.
        """
        experiment = self.repository.retrieveByID(ID)
        return sorted(set(X.result.name for X in experiment.getRecords()))
