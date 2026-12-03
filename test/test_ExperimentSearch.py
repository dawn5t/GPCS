from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from application.query.ExperimentSearch import ExperimentCondition, ExperimentCursorExpired
from application.query.Context import ContextQuery
from model.context.Context import BaseContext
from model.experiment.Gene import BaseGene
from model.relationship.Maintenance import createRelationshipIndex
from application.query.Experiment import ExperimentQuery
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.relationship import Index as relationshipIndex
from infrastructure.relationship.Index import RelationshipIndexUnavailable
from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from infrastructure.versioning.Datetime import Date


WRITE_EXPERIMENT = """
import sys
from application.query.Experiment import ExperimentQuery
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.versioning.Datetime import Date
from model.experiment.Experiment import BaseExperiment

query = ExperimentQuery(BaseServiceConfig(staticResourcePath=sys.argv[1]))
query.repository.deposit(BaseExperiment(3, name='Published', date=Date.fromString('2026-01-01')))
"""


class ExperimentSearchTests(unittest.TestCase):
    def test_same_record_conditions_cannot_match_different_records(self):
        with tempfile.TemporaryDirectory() as folder:
            query = ExperimentQuery(BaseServiceConfig(staticResourcePath=folder))
            experiment = BaseExperiment(1, name='Split conditions', date=Date.fromString('2026-01-01'))
            experiment.addRecord(BaseMeasurement('a', BaseMeasure('signal', 1), environment=BaseEnvironment({BaseMeasure('temperature', 30, 'C')})))
            experiment.addRecord(BaseMeasurement('b', BaseMeasure('signal', 1), environment=BaseEnvironment({BaseMeasure('medium', 'YPD')})))
            query.repository.deposit(experiment)
            result = query.search(
                conditions=[ExperimentCondition('temperature', 'eq', 30, 'C', 'record'),
                            ExperimentCondition('medium', 'eq', 'YPD', None, 'record')],
                checkConditionFields=True,
            )
            self.assertEqual(result.total, 0)
            self.assertEqual(result.items, [])
            self.assertEqual([(check.field, check.state) for check in result.conditionFieldChecks],
                             [('temperature', 'present'), ('medium', 'present')])

class ExperimentSearchPagingTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.projectionPath = Path(folder) / '.relationships' / 'index.sqlite3'
        self.config = BaseServiceConfig(staticResourcePath=folder)
        self.query = ExperimentQuery(self.config)
        ContextQuery(self.config).repository.deposit(BaseContext(1, 'translation', 'Yeast', name='Y'))
        ContextQuery(self.config).repository.deposit(BaseContext(2, 'translation', 'E. coli', name='E'))

    def add(self, ID, host=1, temperature=30, unit='C'):
        item = BaseExperiment(ID, name=f'Experiment {ID}', date=Date.fromString('2026-01-01'), globalEnvironment=BaseEnvironment({BaseMeasure('temperature', 20, 'C'),BaseMeasure('medium','YPD')}))
        item.addRecord(BaseMeasurement(f'r{ID}',BaseMeasure('signal',1),gene=BaseGene(host, set()),environment=BaseEnvironment({BaseMeasure('temperature',temperature,unit)})))
        self.query.repository.deposit(item)
        return item

    def corruptProjection(self, experimentID):
        with closing(sqlite3.connect(self.projectionPath)) as connection, connection:
            connection.execute('UPDATE experiments SET payload=? WHERE ID=?', ('{', experimentID))

    def dropConditionFieldIndex(self):
        with closing(sqlite3.connect(self.projectionPath)) as connection, connection:
            connection.execute("DELETE FROM metadata WHERE name = 'condition_fields_indexed'")
            connection.execute('DROP TABLE IF EXISTS condition_fields')

    def projectionBody(self, experimentID):
        with closing(sqlite3.connect(self.projectionPath)) as connection:
            return connection.execute('SELECT payload FROM experiments WHERE ID=?', (experimentID,)).fetchone()[0]

    def checkForMissingHost(self, names=('Medium', 'Missing')):
        conditions = [ExperimentCondition(name, 'eq', 'value') for name in names]
        page = self.query.search(['Missing host'], conditions, checkConditionFields=True)
        self.assertEqual(page.total, 0)
        return [(check.field, check.state) for check in page.conditionFieldChecks]

    def publishFromAnotherProcess(self):
        process = subprocess.run(
            [sys.executable, '-B', '-c', WRITE_EXPERIMENT, self.config.staticResource.staticPath],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(self.query.search().items[-1].name, 'Published')

    def test_positive_search_checks_requested_spellings_without_reading_other_hosts(self):
        self.add(1)
        self.add(2, host=2)
        self.corruptProjection(2)
        conditions = [
            ExperimentCondition('Medium', 'eq', 'YPD'),
            ExperimentCondition('medium', 'eq', 'YPD'),
            ExperimentCondition('Medium', 'contains', 'YPD'),
        ]

        page = self.query.search(['Yeast'], conditions, checkConditionFields=True)

        self.assertEqual([item.experimentId for item in page.items], [1])
        self.assertEqual(page.items[0].recordIds, ['r1'])
        self.assertEqual([(check.field, check.state) for check in page.conditionFieldChecks],
                         [('Medium', 'present'), ('medium', 'present')])

    def test_empty_result_checks_names_across_hosts_and_condition_scopes(self):
        self.add(1)
        other = BaseExperiment(
            2, name='Other host', date=Date.fromString('2026-01-01'),
            globalEnvironment=BaseEnvironment({BaseMeasure('GlobalOnly', 'G')}),
        )
        other.addRecord(BaseMeasurement(
            'other', BaseMeasure('signal', 1), gene=BaseGene(2, set()),
            environment=BaseEnvironment({BaseMeasure('CustomBatch', 'batch-1')}),
        ))
        self.query.repository.deposit(other)
        conditions = [
            ExperimentCondition('custombatch', 'eq', 'batch-1'),
            ExperimentCondition('GlobalOnly', 'eq', 'G', scope='record'),
            ExperimentCondition('Unregistered', 'eq', 'value'),
        ]

        page = self.query.search(['Yeast'], conditions, checkConditionFields=True)

        self.assertEqual(page.total, 0)
        self.assertEqual(page.items, [])
        self.assertEqual([(check.field, check.state) for check in page.conditionFieldChecks],
                         [('custombatch', 'present'), ('GlobalOnly', 'present'), ('Unregistered', 'absent')])

    def test_indexed_condition_fields_resolve_without_scanning_experiment_payloads(self):
        self.add(1)
        self.add(2, host=2)
        self.corruptProjection(2)
        with (patch.object(relationshipIndex, 'FIELD_SCAN_MAX_PROJECTIONS', 0),
              patch.object(relationshipIndex, 'FIELD_SCAN_MAX_SECONDS', 0.0)):
            self.assertEqual(
                self.checkForMissingHost(('Medium', 'MEDIUM', 'Unregistered')),
                [('Medium', 'present'), ('MEDIUM', 'present'), ('Unregistered', 'absent')],
            )

    def test_indexed_condition_fields_refresh_after_deposit_discard_and_rebuild(self):
        self.add(1)
        unique = BaseExperiment(
            2, name='Unique field', date=Date.fromString('2026-01-01'),
            globalEnvironment=BaseEnvironment({BaseMeasure('UniqueMarker', 'on')}),
        )
        unique.addRecord(BaseMeasurement(
            'u1', BaseMeasure('signal', 1), gene=BaseGene(2, set()),
            environment=BaseEnvironment({BaseMeasure('RecordOnlyTag', 'r1')}),
        ))
        self.query.repository.deposit(unique)
        self.assertEqual(
            self.checkForMissingHost(('uniquemarker', 'RecordOnlyTag', 'Missing')),
            [('uniquemarker', 'present'), ('RecordOnlyTag', 'present'), ('Missing', 'absent')],
        )
        self.query.repository.discard(2)
        self.assertEqual(
            self.checkForMissingHost(('uniquemarker', 'RecordOnlyTag', 'Medium')),
            [('uniquemarker', 'absent'), ('RecordOnlyTag', 'absent'), ('Medium', 'present')],
        )
        createRelationshipIndex(self.config.staticResource).rebuild()
        self.assertEqual(
            self.checkForMissingHost(('uniquemarker', 'Medium')),
            [('uniquemarker', 'absent'), ('Medium', 'present')],
        )

    def test_corrupt_condition_field_index_reports_unavailable_and_releases_writer(self):
        self.add(1)
        with closing(sqlite3.connect(self.projectionPath)) as connection, connection:
            connection.execute('DROP TABLE condition_fields')
        with self.assertRaises(RelationshipIndexUnavailable):
            self.checkForMissingHost()
        self.publishFromAnotherProcess()

        with closing(sqlite3.connect(self.projectionPath)) as connection, connection:
            connection.execute("UPDATE metadata SET value = 'invalid' WHERE name = 'condition_fields_indexed'")
        with self.assertRaises(RelationshipIndexUnavailable):
            self.checkForMissingHost()
        self.publishFromAnotherProcess()

    def test_field_check_row_budget_distinguishes_exhaustion_and_another_projection(self):
        self.add(1)
        self.dropConditionFieldIndex()
        with patch.object(relationshipIndex, 'FIELD_SCAN_MAX_PROJECTIONS', 1):
            self.assertEqual(self.checkForMissingHost(), [('Medium', 'present'), ('Missing', 'absent')])
            self.add(2)
            self.dropConditionFieldIndex()
            self.assertEqual(self.checkForMissingHost(), [('Medium', 'present'), ('Missing', 'unverified')])
        self.publishFromAnotherProcess()

    def test_field_check_byte_budgets_count_utf8_and_accept_exact_fits(self):
        self.add(1)
        other = BaseExperiment(
            2, name='培养基' * 30, date=Date.fromString('2026-01-01'),
            globalEnvironment=BaseEnvironment({BaseMeasure('Later', 'value')}),
        )
        self.query.repository.deposit(other)
        self.dropConditionFieldIndex()
        firstSize = len(self.projectionBody(1).encode('utf-8'))
        secondBody = self.projectionBody(2)
        secondSize = len(secondBody.encode('utf-8'))
        names = ('Medium', 'Later', 'Missing')
        limited = [('Medium', 'present'), ('Later', 'unverified'), ('Missing', 'unverified')]
        complete = [('Medium', 'present'), ('Later', 'present'), ('Missing', 'absent')]
        for option, small, exact in (
            ('FIELD_SCAN_MAX_TOTAL_BYTES', firstSize + len(secondBody), firstSize + secondSize),
            ('FIELD_SCAN_MAX_PROJECTION_BYTES', max(firstSize, len(secondBody)), secondSize),
        ):
            with self.subTest(limit=option):
                with patch.object(relationshipIndex, option, small):
                    self.assertEqual(self.checkForMissingHost(names), limited)
                with patch.object(relationshipIndex, option, exact):
                    self.assertEqual(self.checkForMissingHost(names), complete)

    def test_field_check_stops_when_a_projection_decode_crosses_the_deadline(self):
        self.add(1)
        self.query.repository.deposit(BaseExperiment(
            2, name='Later experiment', date=Date.fromString('2026-01-01'),
            globalEnvironment=BaseEnvironment({BaseMeasure('Later', 'value')}),
        ))
        self.dropConditionFieldIndex()
        now = 0.0
        decode = json.loads

        def slowDecode(body):
            nonlocal now
            projection = decode(body)
            if isinstance(projection, dict) and projection.get('experimentId') == 2:
                now = 2.0
            return projection

        with (patch.object(relationshipIndex, 'monotonic', side_effect=lambda: now),
              patch.object(json, 'loads', slowDecode)):
            self.assertEqual(self.checkForMissingHost(('Medium', 'Later')),
                             [('Medium', 'present'), ('Later', 'unverified')])

    def test_complete_field_evidence_skips_later_corruption_and_releases_writer(self):
        self.add(1)
        self.add(2, host=2)
        before = self.query.search().generation
        self.dropConditionFieldIndex()
        self.corruptProjection(2)

        self.assertEqual(self.checkForMissingHost(('MEDIUM',)), [('MEDIUM', 'present')])
        self.publishFromAnotherProcess()
        self.assertNotEqual(self.query.search().generation, before)

    def test_corrupt_field_scan_reports_unavailable_and_releases_writer(self):
        self.add(1)
        self.add(2, host=2)
        self.dropConditionFieldIndex()
        self.corruptProjection(2)

        conditions = [ExperimentCondition('Missing', 'eq', 'value')]
        self.assertIsNone(self.query.search(['Missing host'], conditions).conditionFieldChecks)
        self.assertEqual(self.query.search(['Missing host'], checkConditionFields=True).conditionFieldChecks, [])
        with self.assertRaises(RelationshipIndexUnavailable):
            self.checkForMissingHost()
        self.publishFromAnotherProcess()

    def test_hosts_union_conditions_intersection_override_units_and_empty(self):
        self.add(1)
        self.add(2,2,37)
        self.add(3,1,30,'K')
        conditions=[ExperimentCondition('temperature','eq',30,'C','effective'),ExperimentCondition('medium','eq','ypd',None,'effective')]
        page=self.query.search(['yeast','E. COLI','yeast'],conditions)
        self.assertEqual([i.experimentId for i in page.items],[1])
        self.assertEqual(page.items[0].recordIds,['r1'])
        self.assertEqual([(e.name,e.value,e.scope,e.recordId) for e in page.items[0].conditions],[('temperature',30,'record','r1'),('medium','YPD','experiment','r1'),('host','Yeast','context','r1')])
        self.assertEqual(self.query.search(conditions=[ExperimentCondition('temperature','eq',20,'C','effective')]).total,0)
        self.assertEqual(self.query.search(conditions=[ExperimentCondition('temperature','eq',20,'C','experiment')]).total,3)
        self.assertEqual(self.query.search(['missing']).total,0)
        self.assertEqual(self.query.search(conditions=[ExperimentCondition('temperature','eq',30)]).total,0)

    def test_paging_is_sorted_and_writes_expire_cursor(self):
        self.add(3); self.add(1); self.add(2)
        first=self.query.search(pageSize=1)
        self.assertEqual(first.total,3)
        self.assertEqual(first.items[0].experimentId,1)
        second=self.query.search(pageSize=1,cursor=first.nextCursor)
        third=self.query.search(pageSize=1,cursor=second.nextCursor)
        self.assertEqual([second.items[0].experimentId,third.items[0].experimentId],[2,3])
        self.assertFalse(third.hasMore)
        self.assertIsNone(third.nextCursor)
        self.add(4)
        with self.assertRaises(ExperimentCursorExpired):
            self.query.search(pageSize=1,cursor=first.nextCursor)
        self.query.repository.discard(4)
        self.assertEqual(self.query.search().total,3)

    def test_host_and_condition_must_belong_to_same_record(self):
        item=self.add(1,1,20)
        item.addRecord(BaseMeasurement('other',BaseMeasure('signal',2),gene=BaseGene(2, set()),environment=BaseEnvironment({BaseMeasure('temperature',30,'C')})))
        self.query.repository.deposit(item)
        self.assertEqual(self.query.search(['Yeast'],[ExperimentCondition('temperature','eq',30,'C','record')]).total,0)
        self.assertEqual(self.query.search(['E. coli'],[ExperimentCondition('temperature','eq',30,'C','record')]).items[0].recordIds,['other'])

    def test_empty_and_separate_datasets(self):
        self.assertEqual(self.query.search().total,0)
        self.add(1)
        with tempfile.TemporaryDirectory() as other:
            separate=ExperimentQuery(BaseServiceConfig(staticResourcePath=other))
            separate.repository.deposit(BaseExperiment(2,name='Other',date=Date.fromString('2026-01-01')))
            self.assertEqual([item.experimentId for item in separate.search().items],[2])
            self.assertEqual([item.experimentId for item in self.query.search().items],[1])
            condition = [ExperimentCondition('Medium', 'eq', 'M9')]
            isolated = separate.search(conditions=condition, checkConditionFields=True)
            self.assertEqual([(check.field, check.state) for check in isolated.conditionFieldChecks],
                             [('Medium', 'absent')])
            self.assertEqual(self.checkForMissingHost(('Medium',)), [('Medium', 'present')])

    def test_context_update_and_rebuild_refresh_host_projection(self):
        self.add(1)
        contexts=ContextQuery(self.config).repository
        context=contexts.retrieveByID(1)
        context.host='Updated yeast'
        contexts.deposit(context)
        self.assertEqual(self.query.search(['Yeast']).total,0)
        self.assertEqual(self.query.search(['Updated yeast']).total,1)
        createRelationshipIndex(self.config.staticResource).rebuild()
        self.assertEqual(self.query.search(['Updated yeast']).items[0].recordIds,['r1'])

    def test_repeated_measurements_have_a_real_representative_record(self):
        item=self.add(1)
        item.addRecord(BaseMeasurement('duplicate-measurement',BaseMeasure('other signal',9),gene=BaseGene(1,set()),environment=BaseEnvironment({BaseMeasure('temperature',30,'C')})))
        self.query.repository.deposit(item)
        page=self.query.search(['Yeast'],[ExperimentCondition('temperature','gte',30,'C','record')])
        self.assertEqual(page.total,1)
        self.assertEqual(page.items[0].recordIds,['r1'])
        self.assertEqual(page.items[0].conditions[0].recordId,'r1')
    def test_long_unicode_query_has_a_readable_continuation(self):
        host = '酵母' * 64
        contexts = ContextQuery(self.config).repository
        context = contexts.retrieveByID(1)
        context.host = host
        contexts.deposit(context)
        self.add(1); self.add(2)
        hosts = [host] + [('宿主' * 60) + str(index) for index in range(19)]
        first = self.query.search(hosts=hosts, pageSize=1)
        self.assertTrue(first.hasMore)
        self.assertLess(len(first.nextCursor), 1024)
        second = self.query.search(hosts=hosts, pageSize=1, cursor=first.nextCursor)
        self.assertEqual(second.items[0].experimentId, 2)
