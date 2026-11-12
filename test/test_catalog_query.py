import tempfile
import unittest
from pathlib import Path

from application.query.Method import MethodQuery
from application.query.Filter import QueryFilter
from application.query.Pagination import PaginationOption
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.versioning.Datetime import Date
from model.method.Method import BaseMethod
from model.method.Operation import BaseOperation
from model.Catalog import CatalogOptions
from application.query.Context import ContextQuery
from application.query.Experiment import ExperimentQuery
from model.context.Context import BaseContext
from model.experiment.Experiment import BaseExperiment
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from application.query.Part import PartQuery
from model.part.Part import BasePart
from model.part.Functionality import RbsFunctionality
from model.part.Sequence import PartSequence


class CatalogQueryTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.config = BaseServiceConfig(staticResourcePath=folder,
                                        temporaryResourcePath=folder)
        self.methods = MethodQuery(self.config)
        for ID, name, date in [(1, 'Alpha', '2024-12-31'),
                               (2, 'Beta', '2025-01-01'),
                               (3, 'Gamma', '2025-01-01')]:
            self.methods.repository.deposit(BaseMethod(
                ID, name, BaseOperation([]), date=Date.fromString(date)))

    def test_method_filter_reports_matching_total_even_beyond_last_page(self):
        filters = [QueryFilter('ID', '=', 2)]
        first = self.methods.view(filters, PaginationOption(0, 1))
        self.assertEqual(first.IDs, [2])
        self.assertEqual(first.pagination.itemCount, 1)
        beyond = self.methods.view(filters, PaginationOption(1, 1))
        self.assertEqual(beyond.IDs, [])
        self.assertEqual(beyond.pagination.itemCount, 1)

    def test_date_range_and_sort_apply_before_pagination(self):
        options = CatalogOptions(dateFrom='2025-01-01', dateTo='2025-01-01',
                                 sortBy='date', sortOrder='desc')
        first = self.methods.view(pagination=PaginationOption(0, 1), catalog=options)
        second = self.methods.view(pagination=PaginationOption(1, 1), catalog=options)
        self.assertEqual(first.IDs, [2])
        self.assertEqual(second.IDs, [3])
        self.assertEqual(first.pagination.itemCount, 2)

    def test_unknown_dates_sort_last_and_do_not_match_date_range(self):
        self.methods.repository.deposit(BaseMethod(4, 'Unknown', BaseOperation([]), date='unknown'))
        for order, expected in [('asc', [1, 2, 3, 4]), ('desc', [2, 3, 1, 4])]:
            result = self.methods.view(catalog=CatalogOptions(sortBy='date', sortOrder=order))
            self.assertEqual(result.IDs, expected)
        result = self.methods.view(catalog=CatalogOptions(dateTo='2024-12-30'))
        self.assertEqual(result.IDs, [])
        self.assertEqual(result.pagination.itemCount, 0)

    def test_context_facets_and_multi_host_filters_share_normalization(self):
        query = ContextQuery(self.config)
        for ID, host, kind in [(1, ' E. coli ', 'replication'),
                               (2, 'e. COLI', 'tranlsation'),
                               (3, 'Yeast', 'translation'),
                               (4, 'Other', 'replication')]:
            query.repository.deposit(BaseContext(ID, kind, host, name=f'Context {ID}'))
        facets = query.facets()
        self.assertEqual(len(facets.hosts), 3)
        self.assertEqual(facets.types, ['replication', 'translation'])
        result = query.view(catalog=CatalogOptions(
            hosts=('e. coli', 'Yeast'), types=('translation',)))
        self.assertEqual(result.IDs, [2, 3])
        self.assertEqual(result.pagination.itemCount, 2)

    def test_experiment_dates_sort_all_matches_before_page(self):
        query = ExperimentQuery(self.config)
        for ID, day in [(1, '2024-12-31'), (2, '2026-01-01'), (3, '2025-01-01')]:
            query.repository.deposit(BaseExperiment(ID, name=f'Run {ID}', date=Date.fromString(day)))
        result = query.view(pagination=PaginationOption(0, 1), catalog=CatalogOptions(
            dateFrom='2025-01-01', sortBy='date', sortOrder='desc'))
        self.assertEqual(result.IDs, [2])
        self.assertEqual(result.pagination.itemCount, 2)

    def test_environment_filter_counts_matches_and_combines_date_range(self):
        query = ExperimentQuery(self.config)
        for ID, temperature in [(1, 37), (2, 20), (3, 37)]:
            query.repository.deposit(BaseExperiment(ID, name=f'Run {ID}',
                date=Date.fromString('2025-01-01'), globalEnvironment=BaseEnvironment({
                    BaseMeasure('temperature', temperature, 'C')})))
        result = query.viewByEnvironment([QueryFilter('temperature', '=', 37)],
            pagination=PaginationOption(1, 1), catalog=CatalogOptions(dateFrom='2025-01-01', sortBy='ID'))
        self.assertEqual(result.IDs, [3])
        self.assertEqual(result.pagination.itemCount, 2)

    def test_part_filtered_total_and_name_sort(self):
        query = PartQuery(self.config)
        for ID, name in [(1, 'Zulu'), (2, 'Alpha'), (3, 'Beta')]:
            query.repository.deposit(BasePart(ID, RbsFunctionality(), name=name,
                                             sequence=PartSequence('ATGC')))
        result = query.view([QueryFilter('name', '#', 'a')], PaginationOption(0, 1),
                            catalog=CatalogOptions(sortBy='name'))
        self.assertEqual(result.IDs, [2])
        self.assertEqual(result.pagination.itemCount, 2)
        propertyResult = query.viewByProperty([], [QueryFilter('ID', '=', 2)],
                                               PaginationOption(1, 1))
        self.assertEqual(propertyResult.IDs, [])
        self.assertEqual(propertyResult.pagination.itemCount, 1)

    def test_part_id_query_does_not_require_unrelated_sequence_content(self):
        query = PartQuery(self.config)
        for ID in (1, 2):
            query.repository.deposit(BasePart(ID, RbsFunctionality(), name=f'Part {ID}', sequence=PartSequence('ATGC')))
        unrelated = Path(query.repository.database.dataDirectory(2)) / 'sequence.json'
        unrelated.write_text('unreadable unrelated sequence', encoding='utf-8')
        result = query.view([QueryFilter('ID', '=', 1), QueryFilter('name', '#', 'Part')])
        self.assertEqual(result.IDs, [1])
        self.assertEqual(result.pagination.itemCount, 1)
        missing = query.view([QueryFilter('ID', '=', 99)])
        self.assertEqual(missing.IDs, [])
        self.assertEqual(missing.pagination.itemCount, 0)
        byName = query.view([QueryFilter('name', '=', 'Part 1')])
        self.assertEqual(byName.IDs, [1])
        ordered = query.view(pagination=PaginationOption(0, 1), catalog=CatalogOptions(sortBy='name'))
        self.assertEqual(ordered.IDs, [1])
        self.assertEqual(ordered.pagination.itemCount, 2)


if __name__ == '__main__':
    unittest.main()
