import tempfile
import unittest
from application.query.ExperimentSearch import ExperimentCondition, ExperimentCursorExpired
from application.query.Context import ContextQuery
from model.context.Context import BaseContext
from model.experiment.Gene import BaseGene
from model.relationship.Maintenance import createRelationshipIndex
from application.query.Experiment import ExperimentQuery
from infrastructure.config.Service import BaseServiceConfig
from model.experiment.Experiment import BaseExperiment
from model.experiment.Measurement import BaseMeasurement
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from infrastructure.versioning.Datetime import Date

class ExperimentSearchTests(unittest.TestCase):
    def test_same_record_conditions_cannot_match_different_records(self):
        with tempfile.TemporaryDirectory() as folder:
            query = ExperimentQuery(BaseServiceConfig(staticResourcePath=folder))
            experiment = BaseExperiment(1, name='Split conditions', date=Date.fromString('2026-01-01'))
            experiment.addRecord(BaseMeasurement('a', BaseMeasure('signal', 1), environment=BaseEnvironment({BaseMeasure('temperature', 30, 'C')})))
            experiment.addRecord(BaseMeasurement('b', BaseMeasure('signal', 1), environment=BaseEnvironment({BaseMeasure('medium', 'YPD')})))
            query.repository.deposit(experiment)
            result = query.search(conditions=[ExperimentCondition('temperature', 'eq', 30, 'C', 'record'), ExperimentCondition('medium', 'eq', 'YPD', None, 'record')])
            self.assertEqual(result.total, 0)
            self.assertEqual(result.items, [])

class ExperimentSearchPagingTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.config = BaseServiceConfig(staticResourcePath=folder)
        self.query = ExperimentQuery(self.config)
        ContextQuery(self.config).repository.deposit(BaseContext(1, 'translation', 'Yeast', name='Y'))
        ContextQuery(self.config).repository.deposit(BaseContext(2, 'translation', 'E. coli', name='E'))

    def add(self, ID, host=1, temperature=30, unit='C'):
        item = BaseExperiment(ID, name=f'Experiment {ID}', date=Date.fromString('2026-01-01'), globalEnvironment=BaseEnvironment({BaseMeasure('temperature', 20, 'C'),BaseMeasure('medium','YPD')}))
        item.addRecord(BaseMeasurement(f'r{ID}',BaseMeasure('signal',1),gene=BaseGene(host, set()),environment=BaseEnvironment({BaseMeasure('temperature',temperature,unit)})))
        self.query.repository.deposit(item)
        return item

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
