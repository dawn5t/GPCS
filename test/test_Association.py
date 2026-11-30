import tempfile
import unittest
from pathlib import Path
import sqlite3
from unittest.mock import patch

from application.query.Association import AssociationQuery, AssociationCursorExpired
from application.query.Experiment import ExperimentQuery
from infrastructure.relationship.Index import RelationshipIndexUnavailable
from model.relationship.Maintenance import createRelationshipIndex
from application.query.Relationship import RelationshipQuery
from test_infrastructure.relationship.fixtures import makeDataset


class AssociationTests(unittest.TestCase):
    def test_changed_record_references_positions_and_duplicate_ids_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            query = AssociationQuery(config)
            filename = Path(folder) / 'experiment/1/result.tsv'
            original = filename.read_text()
            lines = original.splitlines()
            columns = lines[0].split('\t')
            first = lines[1].split('\t')
            for reference in ('1', '999', '-1', '0.0', 'None'):
                changed = list(first); changed[columns.index('gene')] = reference
                filename.write_text('\n'.join([lines[0], '\t'.join(changed), *lines[2:]]) + '\n')
                with self.assertRaises(RelationshipIndexUnavailable): query.experiments(3)
            for changedLines in ([lines[0], lines[2], lines[1]],
                                 [*lines, lines[1]], [lines[0], '', *lines[1:]]):
                filename.write_text('\n'.join(changedLines) + '\n')
                with self.assertRaises(RelationshipIndexUnavailable): query.experiments(3)
            filename.write_text(original)
            self.assertEqual(query.experiments(3).total, 4)

    def test_associations_need_relation_sources_but_not_unrelated_environment_objects(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            query = AssociationQuery(config)
            baseline = query.experiments(3)
            (Path(folder) / 'experiment/1/environment.tsv').unlink()
            current = query.experiments(3)
            self.assertEqual(current, baseline)
            filename = Path(folder) / 'experiment/1/gene.tsv'
            rows = filename.read_text().splitlines()
            first = rows[1].split('\t'); first[1] = '[]'
            filename.write_text('\n'.join([rows[0], '\t'.join(first), *rows[2:]]) + '\n')
            with self.assertRaises(RelationshipIndexUnavailable): query.experiments(3)

    def test_gene_reference_uses_deduplicated_first_occurrence_order(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            filename = Path(folder) / 'experiment/1/gene.tsv'
            rows = filename.read_text().splitlines()
            self.assertGreaterEqual(len(rows), 3)
            first = rows[1].split('\t'); first[1] = '[3]'
            rows[1] = '\t'.join(first)
            filename.write_text('\n'.join([rows[0], rows[1], rows[1], *rows[2:]]) + '\n')
            createRelationshipIndex(config.staticResource).rebuild()
            row = AssociationQuery(config).experiments(3).items[0]
            self.assertEqual(row.evidence.recordId, 'same')
            # The second gene is still the distinct second entry after source deduplication.
            second = AssociationQuery(config).experiments(7).items[0]
            self.assertEqual((second.experimentId, second.relation, second.evidence.recordId, second.evidence.contextId),
                             (1, 'direct', 'other', 2))

    def test_truncated_record_source_is_unavailable_without_rebuilding(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            query = AssociationQuery(config)
            generation = query.experiments(3).generation
            filename = Path(folder) / 'experiment/1/result.tsv'
            original = filename.read_text()
            filename.write_text('')
            with self.assertRaises(RelationshipIndexUnavailable): query.experiments(3)
            filename.write_text(original)
            self.assertEqual(query.experiments(3).generation, generation)

    def test_source_batch_limits_and_metadata_failure_are_not_zero_or_partial_success(self):
        with tempfile.TemporaryDirectory() as folder:
            config, repositories = makeDataset(folder)
            query = ExperimentQuery(config)
            self.assertEqual(len(query.summaries([1] * 50).items), 1)
            for IDs in ([], [1] * 51, [True], [0], ['1']):
                with self.assertRaises(ValueError): query.summaries(IDs)
            database = repositories['experiment'].database
            metadata = database.metadata(4)
            metadata['recordCount'] = 0
            database.setMetadata(4, metadata)
            with self.assertRaises(RelationshipIndexUnavailable): query.summaries([1, 4])

    def test_relation_filter_counts_are_global_and_output_is_owned_by_caller(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            query = AssociationQuery(config)
            direct = query.experiments(3, relation='direct')
            context = query.experiments(3, relation='context')
            self.assertEqual([row.experimentId for row in direct.items], [1,3])
            self.assertEqual([row.experimentId for row in context.items], [2,4])
            self.assertEqual(direct.counts, context.counts)
            direct.items[1].missing.clear()
            self.assertIn('method', query.experiments(3, relation='direct').items[1].missing)

    def test_cursor_binds_query_generation_scope_and_rejects_malformed_offsets(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as other:
            config, repositories = makeDataset(folder)
            otherConfig, _ = makeDataset(other)
            query = AssociationQuery(config)
            first = query.experiments(3, pageSize=1)
            for arguments in ({'partId': 7}, {'relation': 'direct'}, {'pageSize': 2}):
                with self.assertRaises(ValueError):
                    query.experiments(**({'partId':3, 'pageSize':1, 'cursor':first.nextCursor} | arguments))
            with self.assertRaises(AssociationCursorExpired):
                AssociationQuery(otherConfig).experiments(3, pageSize=1, cursor=first.nextCursor)
            item = repositories['experiment'].retrieveByID(1)
            repositories['experiment'].deposit(item)
            with self.assertRaises(AssociationCursorExpired):
                query.experiments(3, pageSize=1, cursor=first.nextCursor)
            for cursor in ('bad', 'A' * 8193):
                with self.assertRaises(ValueError): query.experiments(3, cursor=cursor)

    def test_legacy_index_remains_readable_but_new_summary_requires_rebuild(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            with sqlite3.connect(Path(folder) / '.relationships/index.sqlite3') as db:
                db.execute("DELETE FROM metadata WHERE name LIKE 'associationSummary%'")
            db.close()
            self.assertEqual(RelationshipQuery(config).view('part',3,'direct-records')['pagination']['total'], 2)
            with self.assertRaises(RelationshipIndexUnavailable): AssociationQuery(config).experiments(3)
            createRelationshipIndex(config.staticResource).rebuild()
            self.assertEqual(AssociationQuery(config).experiments(3).total, 4)

    def test_raw_missing_identity_uses_position_only_when_legacy_reader_preserves_it(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            filename = Path(folder) / 'experiment/1/result.tsv'
            original = filename.read_text().splitlines()
            first = original[1].split('\t'); first[0] = ''
            filename.write_text('\n'.join([original[0], '\t'.join(first), original[2]]) + '\n')
            createRelationshipIndex(config.staticResource).rebuild()
            row = AssociationQuery(config).experiments(3).items[0]
            self.assertIsNone(row.evidence.recordId)
            self.assertEqual(row.evidence.recordIndex, 0)
            second = original[2].split('\t'); second[0] = ''
            filename.write_text('\n'.join([original[0], '\t'.join(first), '\t'.join(second)]) + '\n')
            createRelationshipIndex(config.staticResource).rebuild()
            with self.assertRaises(RelationshipIndexUnavailable): AssociationQuery(config).experiments(3)

    def test_source_name_method_and_context_changes_fail_entire_page(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            for relative, old, new in [('experiment/1/meta.txt','name=Experiment 1','name=Changed'),
                                        ('experiment/1/meta.txt','methodID=1','methodID=99'),
                                        ('method/1/meta.txt','name=Measurement documentation','name=Changed'),
                                        ('context/1/meta.txt','name=Context 1','name=Changed')]:
                filename = Path(folder) / relative
                original = filename.read_text()
                self.assertIn(old, original)
                filename.write_text(original.replace(old, new))
                with self.assertRaises(RelationshipIndexUnavailable): AssociationQuery(config).experiments(3)
                filename.write_text(original)

    def test_method_source_values_are_not_inferred_from_normalized_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            filename = Path(folder) / 'experiment/1/meta.txt'
            original = filename.read_text()
            for raw, sourceState, state, identity in [(None,'absent','unknown',None), ('','empty','unregistered',None),
                    ('0','zero','unknown',0), ('99','id','missing',99), ('None','unknown','unknown',None), ('1','id','registered',1)]:
                lines = [line for line in original.splitlines() if not line.startswith('methodID=')]
                if raw is not None: lines.append('methodID=' + raw)
                filename.write_text('\n'.join(lines) + '\n')
                createRelationshipIndex(config.staticResource).rebuild()
                row = AssociationQuery(config).experiments(3).items[0]
                self.assertEqual((row.methodSourceState,row.methodState,row.methodId), (sourceState,state,identity))
            filename.write_text(original.replace('methodID=1','methodID=1.5'))
            createRelationshipIndex(config.staticResource).rebuild()
            with self.assertRaises(RelationshipIndexUnavailable): AssociationQuery(config).experiments(3)

    def test_duplicate_raw_ids_are_rejected_even_if_reader_already_coalesced_them(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            filename = Path(folder) / 'experiment/1/result.tsv'
            lines = filename.read_text().splitlines()
            columns = lines[0].split('\t')
            first, second = lines[1].split('\t'), lines[2].split('\t')
            first[columns.index('ID')] = second[columns.index('ID')]
            # The old reader keeps the later row; a summary must not declare
            # the lost first row's direct relationship absent or complete.
            filename.write_text('\n'.join([lines[0], '\t'.join(first), '\t'.join(second)]) + '\n')
            createRelationshipIndex(config.staticResource).rebuild()
            with self.assertRaises(RelationshipIndexUnavailable):
                AssociationQuery(config).experiments(3)

    def test_lightweight_source_batch_is_sorted_complete_and_does_not_read_records(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder)
            query = ExperimentQuery(config)
            with patch('model.experiment.ExperimentReader.ExperimentReader.retrieveByID', side_effect=AssertionError('No record reads')):
                result = query.summaries([4, 1, 4])
            self.assertEqual([(row.ID, row.name, row.recordCount) for row in result.items], [(1, 'Experiment 1', 2), (4, 'Experiment 4', 1)])
            self.assertTrue(result.generation)
            with self.assertRaises(LookupError):
                query.summaries([1, 99])

    def test_unique_experiment_pages_preserve_direct_precedence_and_real_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            config, _ = makeDataset(folder, indirectCount=65)
            query = AssociationQuery(config)
            first = query.experiments(3, pageSize=2)
            self.assertEqual(first.total, 4)
            self.assertEqual((first.counts.directExperiments, first.counts.contextExperiments, first.counts.allExperiments), (2, 2, 4))
            self.assertEqual([(row.experimentId, row.relation) for row in first.items], [(1, 'direct'), (2, 'context')])
            self.assertEqual(first.items[0].evidence.recordId, 'same')
            self.assertEqual(first.items[1].methodName, 'Measurement documentation')
            last = query.experiments(3, pageSize=2, cursor=first.nextCursor)
            self.assertEqual([(row.experimentId, row.relation) for row in last.items], [(3, 'direct'), (4, 'context')])
            self.assertEqual(last.items[0].methodState, 'missing')
            self.assertFalse(last.hasMore)
            self.assertIsNone(last.nextCursor)
            self.assertTrue(last.partial)
            self.assertEqual(query.experiments(32).total, 0)
