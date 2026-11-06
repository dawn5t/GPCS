import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

from application.maintenance.RebuildRelationships import rebuildRelationships
from application.query.Relationship import (
    RelationshipQuery, RelationshipNotFound, RelationshipIndexUnavailable,
    RelationshipInvalidQuery)
from model.relationship.Maintenance import createRelationshipIndex
from infrastructure.relationship.Index import RelationshipIndex
from infrastructure.database.StaticResource import BaseStaticResource
from model.experiment.ExperimentReader import ExperimentReader
from test_infrastructure.relationship.fixtures import makeDataset


class RelationshipIndexTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.config, self.repositories = makeDataset(self.temporary.name)
        self.query = RelationshipQuery(self.config)

    def ready(self):
        return rebuildRelationships(self.config)

    def test_semantics_counts_missing_references_and_experiment_exclusion(self):
        self.ready()
        direct = self.query.view("part", 3, "direct-records")
        self.assertEqual(direct["counts"], {"directRecords": 2, "structuralContexts": 2, "contextRecords": 3})
        self.assertEqual([row["key"] for row in direct["items"]], ["1:same", "3:same"])
        self.assertEqual(direct["items"][1]["missing"], ["context", "method", "part"])
        self.assertTrue(direct["partial"])
        indirect = self.query.view("part", 3, "context-records")
        self.assertEqual([row["key"] for row in indirect["items"]], ["2:1", "2:2", "4:same"])
        contexts = self.query.view("part", 3, "structural-contexts")
        self.assertEqual([row["contextID"] for row in contexts["items"]], ["1", "2"])
        structural = self.query.view("context", 1, "structural-parts")
        self.assertEqual([row["partID"] for row in structural["items"]], ["3", "7", "99"])
        self.assertEqual(structural["items"][-1]["missing"], ["part"])
        context = self.query.view("context", 1, "records")
        self.assertEqual(context["counts"], {"records": 3, "structuralParts": 3})
        self.assertEqual(len(context["items"]), 3)

    def test_legacy_uuid_generation_remains_readable(self):
        legacy = 'fb323f9060fb47a2bb90d7c9344f8757'
        with patch.object(RelationshipIndex, 'newGeneration', return_value=legacy):
            self.ready()
        result = self.query.view('part', 3, 'direct-records')
        self.assertEqual(result['indexVersion'], legacy)
        self.assertEqual(result['counts']['directRecords'], 2)

    def test_indexed_reads_do_not_enumerate_or_load_sources(self):
        self.ready()
        with patch.object(BaseStaticResource, "idList", side_effect=AssertionError("source scan")), \
             patch.object(ExperimentReader, "retrieveByID", side_effect=AssertionError("source read")), \
             patch.object(RelationshipIndex, "rebuild", side_effect=AssertionError("GET rebuild")), \
             patch("os.listdir", side_effect=AssertionError("enumeration")):
            result = self.query.view("part", 3, "direct-records", pageSize=1)
            self.assertEqual(len(result["items"]), 1)
            self.assertTrue(result["pagination"]["hasMore"])

    def test_rebuild_enumerates_experiments_once(self):
        original = BaseStaticResource.idList
        calls = []
        def counted(database):
            calls.append(database.path)
            return original(database)
        with patch.object(BaseStaticResource, "idList", new=counted):
            self.ready()
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0].endswith("experiment"))

    def test_pages_empty_valid_root_and_unknown_root(self):
        self.ready()
        first = self.query.view("part", 3, "context-records", 1, 2)
        second = self.query.view("part", 3, "context-records", 2, 2)
        third = self.query.view("part", 3, "context-records", 3, 2)
        self.assertEqual([row["key"] for row in first["items"] + second["items"]], ["2:1", "2:2", "4:same"])
        self.assertFalse(second["pagination"]["hasMore"])
        self.assertEqual(third["items"], [])
        self.assertEqual(third["pagination"]["total"], 3)
        empty = self.query.view("part", 32, "direct-records")
        self.assertEqual(empty["counts"], {"directRecords": 0, "structuralContexts": 0, "contextRecords": 0})
        self.assertFalse(empty["partial"])
        with self.assertRaises(RelationshipNotFound):
            self.query.view("part", 999, "direct-records")

    def test_duplicate_parts_and_position_fallback_preserve_record_identity(self):
        from model.experiment.Measurement import BaseMeasurement
        from model.experiment.Gene import BaseGene
        from model.quantity.Measure import BaseMeasure
        original = ExperimentReader.retrieveByID
        def retrieve(repository, ID):
            experiment = original(repository, ID)
            if ID == 1:
                records = [
                    BaseMeasurement(None, BaseMeasure("signal", 1),
                                    gene=BaseGene(contextID=1, partIDs={3})),
                    BaseMeasurement(None, BaseMeasure("signal", 2),
                                    gene=BaseGene(contextID=1, partIDs={3})),
                    BaseMeasurement("index-0", BaseMeasure("signal", 3),
                                    gene=BaseGene(contextID=1, partIDs={3}))]
                records[0].gene.partIDs = [3, 3, 7]
                experiment.records = records
            return experiment
        with patch.object(ExperimentReader, "retrieveByID", new=retrieve):
            self.ready()
        result = self.query.view("part", 3, "direct-records")
        self.assertEqual(result["counts"]["directRecords"], 4)
        self.assertEqual(len({row["key"] for row in result["items"]}), 4)
        self.assertEqual(result["items"][0]["partIDs"], ["3", "7"])
        self.assertEqual([row["recordID"] for row in result["items"][:2]], [None, None])
        self.assertEqual([row["recordIndex"] for row in result["items"][:2]], [0, 1])

    def test_rebuild_refreshes_renames_and_deleted_link_flags(self):
        first = self.ready()["indexVersion"]
        context = self.repositories["context"].retrieveByID(1)
        context.name = "Renamed context"
        self.repositories["context"].deposit(context)
        self.repositories["method"].discard(1)
        self.repositories["part"].discard(7)
        second = self.ready()["indexVersion"]
        self.assertNotEqual(first, second)
        result = self.query.view("context", 1, "records")
        self.assertEqual(result["items"][0]["contextName"], "Renamed context")
        self.assertEqual(result["items"][0]["missing"], ["method", "part"])
        self.assertTrue(result["partial"])

    def test_invalid_queries(self):
        for args in (("method", 1, "records"), ("part", 3, "records"),
                     ("part", "bad", "direct-records"), ("part", -1, "direct-records"),
                     ("part", True, "direct-records"), ("part", 3, "direct-records", 0),
                     ("part", 3, "direct-records", 1, 101)):
            with self.subTest(args=args), self.assertRaises(RelationshipInvalidQuery):
                self.query.view(*args)

    def test_missing_corrupt_generation_mismatch_and_recovery(self):
        shutil.rmtree(self.query.index.directory)
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view("part", 3, "direct-records")
        first = self.ready()["indexVersion"]
        index = self.query.index
        index.filename.write_bytes(b"invalid sqlite")
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view("part", 3, "direct-records")
        second = self.ready()["indexVersion"]
        self.assertNotEqual(first, second)
        state = json.loads(index.stateFile.read_text())
        state["generation"] = "wrong"
        index.stateFile.write_text(json.dumps(state))
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view("part", 3, "direct-records")
        self.ready()
        self.assertEqual(self.query.view("part", 3, "direct-records")["pagination"]["total"], 2)

    def test_all_repository_writes_and_deletes_publish(self):
        for entity, ID, kind in (("part", 7, "direct-records"),
                                 ("context", 2, "records"),
                                 ("experiment", 4, None), ("method", 1, None)):
            with self.subTest(entity=entity):
                self.ready()
                repository = self.repositories[entity]
                item = repository.retrieveByID(ID)
                repository.deposit(item)
                self.query.view("part", 3, "direct-records")
                self.ready()
                repository.discard(ID)
                self.query.view("part", 3, "direct-records")
                repository.deposit(item)
        self.ready()

    def test_failed_write_is_dirty_before_first_source_io(self):
        self.ready()
        item = self.repositories["experiment"].retrieveByID(4)
        from infrastructure.file.Metafile import BaseMetafile
        def fail(*args, **kwargs):
            with self.assertRaises(RelationshipIndexUnavailable):
                self.query.view("part", 3, "direct-records")
            raise OSError("injected source failure")
        with patch.object(BaseMetafile, "put", side_effect=fail):
            with self.assertRaises(OSError):
                self.repositories["experiment"].deposit(item)
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view("part", 3, "direct-records")
        self.ready()

    def test_failed_rebuild_does_not_publish_old_generation(self):
        self.ready()
        with patch.object(RelationshipIndex, "_populate", side_effect=RuntimeError("injected")):
            with self.assertRaises(RelationshipIndexUnavailable):
                self.ready()
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view("part", 3, "direct-records")
        self.assertEqual(list(self.query.index.directory.glob("build-*.sqlite3")), [])

    def test_writer_and_rebuild_share_coordination(self):
        self.ready()
        entered = threading.Event()
        finished = threading.Event()
        failures = []
        def rebuild():
            entered.set()
            try:
                self.ready()
            except Exception as error:
                failures.append(error)
            finally:
                finished.set()
        with createRelationshipIndex(self.config.staticResource).mutation():
            thread = threading.Thread(target=rebuild)
            thread.start()
            self.assertTrue(entered.wait(2))
            self.assertFalse(finished.wait(0.15))
            with self.assertRaises(RelationshipIndexUnavailable):
                self.query.view("part", 3, "direct-records")
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual(self.query.view("part", 3, "direct-records")["pagination"]["total"], 2)

    def test_separate_datasets_cannot_reuse_copied_index(self):
        self.ready()
        with tempfile.TemporaryDirectory() as other:
            config, _ = makeDataset(other)
            otherIndex = RelationshipQuery(config).index
            shutil.copytree(self.query.index.directory, otherIndex.directory, dirs_exist_ok=True)
            with self.assertRaises(RelationshipIndexUnavailable):
                RelationshipQuery(config).view("part", 3, "direct-records")
            rebuildRelationships(config)
            self.assertEqual(RelationshipQuery(config).view("part", 3, "direct-records")["pagination"]["total"], 2)


class ReadOnlyIndexTests(unittest.TestCase):
    def test_unconfigured_writer_fails_before_source_or_state_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            from infrastructure.config.Database import BaseDatabaseConfig
            index = RelationshipIndex(BaseDatabaseConfig(folder))
            with self.assertRaisesRegex(ValueError, 'scanner'):
                index.rebuild()
            with self.assertRaisesRegex(ValueError, 'scanner'):
                with index.mutation():
                    self.fail('An unconfigured writer entered source mutation')
            self.assertFalse(index.directory.exists())


class GenerationTests(unittest.TestCase):
    def test_published_generation_has_readable_utc_time_and_unique_suffix(self):
        from infrastructure.config.Service import BaseServiceConfig
        with tempfile.TemporaryDirectory() as directory:
            index = createRelationshipIndex(BaseServiceConfig(staticResourcePath=directory).staticResource)
            first = index.rebuild()['indexVersion']
            second = index.rebuild()['indexVersion']
            self.assertRegex(first, r'^\d{8}T\d{12}Z-[0-9a-f]{32}$')
            self.assertNotEqual(first, second)

    def test_fixed_and_backwards_clock_still_publishes_distinct_generations(self):
        from datetime import datetime, timezone
        from infrastructure.config.Service import BaseServiceConfig
        with tempfile.TemporaryDirectory() as directory:
            index = createRelationshipIndex(BaseServiceConfig(staticResourcePath=directory).staticResource)
            later = datetime(2026, 11, 6, 12, tzinfo=timezone.utc)
            earlier = datetime(2026, 11, 5, 12, tzinfo=timezone.utc)
            with patch('infrastructure.relationship.Index.datetime') as clock:
                clock.now.side_effect = [later, later, earlier]
                generations = [index.rebuild()['indexVersion'] for _ in range(3)]
            self.assertEqual(len(set(generations)), 3)
            self.assertTrue(generations[0].startswith('20261106T120000000000Z-'))
            self.assertTrue(generations[2].startswith('20261105T120000000000Z-'))
            self.assertEqual(json.loads(index.stateFile.read_text())['generation'], generations[-1])


if __name__ == "__main__":
    unittest.main()
