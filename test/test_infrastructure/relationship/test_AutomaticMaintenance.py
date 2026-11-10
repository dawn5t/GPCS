"""Automatic publication, durable failures, batching and real SQLite coordination."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from application.maintenance.RelationshipBatch import relationshipBatch
from application.maintenance.RebuildRelationships import rebuildRelationships
from application.query.Relationship import RelationshipQuery
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.file.Metafile import BaseMetafile
from model.relationship.Maintenance import createRelationshipIndex
from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable
from test_infrastructure.relationship.fixtures import makeDataset


class AutomaticIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config, self.repositories = makeDataset(self.temp.name)
        self.index = createRelationshipIndex(self.config.staticResource)
        self.query = RelationshipQuery(self.config)

    def state(self):
        return json.loads(self.index.stateFile.read_text())['status']

    def write(self, name='Changed'):
        item = self.repositories['part'].retrieveByID(3)
        item.name = name
        return self.repositories['part'].deposit(item)

    def test_eager_read_modify_write_serializes_before_retrieval(self):
        attempting, retrieved, done = threading.Event(), threading.Event(), threading.Event()
        failures = []
        repository = self.repositories['part']
        def second_update():
            attempting.set()
            try:
                with relationshipBatch(self.config, eager=True):
                    item = repository.retrieveByID(3)
                    retrieved.set()
                    item.note = 'second note'
                    repository.deposit(item)
            except BaseException as error:
                failures.append(error)
            finally:
                done.set()
        with relationshipBatch(self.config, eager=True):
            item = repository.retrieveByID(3)
            thread = threading.Thread(target=second_update)
            thread.start()
            self.assertTrue(attempting.wait(2))
            self.assertFalse(retrieved.wait(.15))
            item.name = 'first name'
            repository.deposit(item)
            self.assertFalse(done.is_set())
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(failures, [])
        self.assertTrue(retrieved.is_set())
        result = repository.retrieveByID(3)
        self.assertEqual((result.name, result.note), ('first name', 'second note'))
        self.assertEqual(self.state(), 'ready')

    def test_eager_no_write_preserves_generation_and_state(self):
        before = self.index.stateFile.read_bytes()
        with patch.object(RelationshipIndex, '_populate', side_effect=AssertionError('no-op rebuild')):
            with relationshipBatch(self.config, eager=True):
                self.repositories['part'].retrieveByID(3)
                self.assertEqual(self.index.stateFile.read_bytes(), before)
            self.assertEqual(self.index.stateFile.read_bytes(), before)
        # A subsequent independent write confirms eager no-op released its lock.
        self.write()
        self.assertEqual(self.state(), 'ready')

    def test_eager_lazy_nesting_builds_once_and_retains_outer_lock(self):
        original = RelationshipIndex._populate
        builds = []
        def populate(index, connection):
            builds.append(index.root)
            return original(index, connection)
        for outerEager, innerEager in ((True, False), (False, True)):
            builds.clear()
            with patch.object(RelationshipIndex, '_populate', new=populate):
                with relationshipBatch(self.config, eager=outerEager):
                    with relationshipBatch(self.config, eager=innerEager):
                        self.write('inner')
                    self.assertEqual(builds, [])
                    # Inner eager acquisition belongs to the outer lazy scope.
                    with self.assertRaises(RelationshipIndexUnavailable):
                        self.query.view('part', 3, 'direct-records')
                    self.write('outer')
                self.assertEqual(len(builds), 1)
            self.assertEqual(self.state(), 'ready')

    def test_eager_failed_enter_cleans_registry_and_allows_next_scope(self):
        original = RelationshipIndex.coordinate
        attempts = []
        @contextmanager
        def firstFails(index, writing=False):
            attempts.append(writing)
            if len(attempts) == 1:
                raise RelationshipIndexUnavailable('injected acquisition failure')
            with original(index, writing=writing):
                yield
        before = self.index.stateFile.read_bytes()
        with patch.object(RelationshipIndex, 'coordinate', new=firstFails):
            with self.assertRaisesRegex(RelationshipIndexUnavailable, 'injected acquisition failure'):
                with relationshipBatch(self.config, eager=True):
                    self.fail('must not enter')
            self.assertEqual(self.index.stateFile.read_bytes(), before)
            with relationshipBatch(self.config, eager=True):
                self.write()
        self.assertEqual(attempts, [True, True])
        self.assertEqual(self.state(), 'ready')

    def test_first_write_builds_and_success_is_immediately_visible(self):
        shutil.rmtree(self.index.directory)
        self.assertEqual(self.write(), 3)
        self.assertEqual(self.state(), 'ready')
        result = self.query.view('context', 1, 'structural-parts')
        self.assertEqual(result['items'][0]['partName'], 'Changed')

    def test_nested_alias_batches_rebuild_once_and_noop_has_no_side_effects(self):
        old = self.query.view('part', 3, 'direct-records')['indexVersion']
        alias = BaseServiceConfig(staticResourcePath=str(Path(self.temp.name) / 'part' / '..'))
        original = RelationshipIndex._populate
        calls = []
        def populate(index, connection):
            calls.append(index.root)
            return original(index, connection)
        with patch.object(RelationshipIndex, '_populate', new=populate):
            with relationshipBatch(self.config):
                self.write('one')
                with relationshipBatch(alias):
                    self.write('two')
                    self.repositories['method'].discard(1)
                self.assertEqual(calls, [])
                with self.assertRaises(RelationshipIndexUnavailable):
                    self.query.view('part', 3, 'direct-records')
            self.assertEqual(len(calls), 1)
            with relationshipBatch(self.config):
                with relationshipBatch(alias):
                    pass
            self.assertEqual(len(calls), 1)
        self.assertNotEqual(old, self.query.view('part', 3, 'direct-records')['indexVersion'])
        with tempfile.TemporaryDirectory() as empty:
            config = BaseServiceConfig(staticResourcePath=empty)
            with relationshipBatch(config):
                pass
            self.assertFalse((Path(empty) / '.relationships').exists())

    def test_caught_inner_source_failure_poisoned_until_explicit_rebuild(self):
        with relationshipBatch(self.config):
            self.write('before')
            try:
                with relationshipBatch(self.config):
                    with patch.object(BaseMetafile, 'put', side_effect=OSError('source failure')):
                        self.write('failed')
            except OSError:
                pass
            self.write('after')
        self.assertEqual(self.state(), 'source-failed')
        self.write('unrelated later success')
        self.assertEqual(self.state(), 'source-failed')
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('part', 3, 'direct-records')
        rebuildRelationships(self.config)
        self.assertEqual(self.state(), 'ready')

    def test_build_failure_preserves_source_return_and_retries_next_write(self):
        with self.assertLogs('infrastructure.relationship.Index', level='ERROR'):
            with patch.object(RelationshipIndex, '_populate', side_effect=OSError('index failure')):
                self.assertEqual(self.write('persisted'), 3)
        self.assertEqual(self.repositories['part'].retrieveByID(3).name, 'persisted')
        self.assertEqual(self.state(), 'rebuild-failed')
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('part', 3, 'direct-records')
        self.assertEqual(list(self.index.directory.glob('build-*.sqlite3')), [])
        self.write('retry')
        self.assertEqual(self.state(), 'ready')

    def test_unsafe_states_cannot_be_blessed_by_later_writes(self):
        for status in ('source-in-progress', 'source-failed', 'dirty'):
            with self.subTest(status=status):
                with self.index.coordinate(writing=True):
                    self.index.writeState(status, 'interrupted')
                self.write()
                self.assertEqual(self.state(), 'source-failed')
                with patch.object(RelationshipIndex, '_populate', side_effect=OSError('failed explicit rebuild')):
                    with self.assertRaises(RelationshipIndexUnavailable):
                        rebuildRelationships(self.config)
                self.write()
                self.assertEqual(self.state(), 'source-failed')
                rebuildRelationships(self.config)

    def test_explicit_build_failure_is_retryable_when_source_was_safe(self):
        with patch.object(RelationshipIndex, '_populate', side_effect=OSError('index failure')):
            with self.assertRaises(RelationshipIndexUnavailable):
                rebuildRelationships(self.config)
        self.assertEqual(self.state(), 'rebuild-failed')
        self.write()
        self.assertEqual(self.state(), 'ready')

    def test_batch_exception_without_source_failure_is_conservatively_dirty(self):
        try:
            with relationshipBatch(self.config):
                self.write()
                raise ValueError('aborted logical batch')
        except ValueError:
            pass
        self.assertEqual(self.state(), 'source-failed')

    def test_writer_threads_serialize_and_datasets_are_independent(self):
        started, done = threading.Event(), threading.Event()
        failures = []
        def write():
            started.set()
            try:
                self.write('other thread')
            except BaseException as error:
                failures.append(error)
            finally:
                done.set()
        with tempfile.TemporaryDirectory() as other:
            config, repositories = makeDataset(other)
            with relationshipBatch(self.config):
                self.write('held')
                thread = threading.Thread(target=write)
                thread.start()
                self.assertTrue(started.wait(2))
                self.assertFalse(done.wait(.15))
                item = repositories['part'].retrieveByID(3)
                repositories['part'].deposit(item)
                self.assertEqual(RelationshipQuery(config).view('part', 3, 'direct-records')['pagination']['total'], 2)
            thread.join(5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(failures, [])
            self.assertEqual(self.repositories['part'].retrieveByID(3).name, 'other thread')
            self.assertEqual(self.state(), 'ready')

    def test_process_termination_leaves_durable_uncertainty(self):
        script = '''import os,sys
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.relationship.Index import RelationshipIndex
from model.relationship.Maintenance import createRelationshipIndex
index=createRelationshipIndex(BaseServiceConfig(staticResourcePath=sys.argv[1]).staticResource)
with index.mutation():
    os._exit(23)
'''
        result = subprocess.run([sys.executable, '-c', script, self.temp.name], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 23, result.stderr)
        self.assertEqual(self.state(), 'source-in-progress')
        self.write()
        self.assertEqual(self.state(), 'source-failed')
        rebuildRelationships(self.config)
        self.assertEqual(self.state(), 'ready')

    def test_other_process_cannot_rebuild_while_batch_holds_lock(self):
        script = '''import sys
from application.maintenance.RebuildRelationships import rebuildRelationships
from infrastructure.config.Service import BaseServiceConfig
print('started', flush=True)
rebuildRelationships(BaseServiceConfig(staticResourcePath=sys.argv[1]))
print('finished', flush=True)
'''
        process = None
        try:
            with relationshipBatch(self.config):
                self.write()
                process = subprocess.Popen([sys.executable, '-c', script, self.temp.name], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                self.assertEqual(process.stdout.readline().strip(), 'started')
                with self.assertRaises(subprocess.TimeoutExpired):
                    process.wait(timeout=.15)
            output, errors = process.communicate(timeout=15)
            self.assertEqual(process.returncode, 0, errors)
            self.assertEqual(output.strip(), 'finished')
        finally:
            if process is not None:
                if process.poll() is None:
                    process.kill()
                process.communicate()

    def test_coordination_release_failure_does_not_override_source_result(self):
        original = RelationshipIndex.coordinate
        @contextmanager
        def broken(index, writing=False):
            with original(index, writing):
                yield
            if writing:
                raise OSError('rollback/release failure')
        with self.assertLogs('infrastructure.relationship.Index', level='ERROR'):
            with patch.object(RelationshipIndex, 'coordinate', new=broken):
                self.assertEqual(self.write(), 3)
        self.assertEqual(self.state(), 'ready')
        self.write('next')
        self.assertEqual(self.state(), 'ready')

    def test_failed_source_retains_original_error_when_release_also_fails(self):
        original = RelationshipIndex.coordinate
        @contextmanager
        def broken(index, writing=False):
            with original(index, writing):
                yield
            raise OSError('release failure')
        with self.assertLogs('infrastructure.relationship.Index', level='ERROR'):
            with patch.object(RelationshipIndex, 'coordinate', new=broken):
                with patch.object(BaseMetafile, 'put', side_effect=ValueError('original source error')):
                    with self.assertRaisesRegex(ValueError, 'original source error'):
                        self.write()
        self.assertEqual(self.state(), 'source-failed')

    def test_application_sequence_and_file_registration_build_once(self):
        from application.registration.Part import PartRegistration
        from application.registration.File import FileRegistration
        from application.registration.Result import SingleRegistrationResult
        from model.part.Part import BasePart
        from model.part.Functionality import BaseFunctionality
        from types import SimpleNamespace

        service = PartRegistration(self.config)
        parts = [BasePart(41, BaseFunctionality(), name="first"),
                 BasePart(42, BaseFunctionality(), name="second")]
        original = RelationshipIndex._populate
        calls = []
        def populate(index, connection):
            calls.append(index.root)
            return original(index, connection)
        with patch.object(RelationshipIndex, '_populate', new=populate):
            with patch('application.registration.Part.BasePartFactory.availableFunctionality', return_value=['test']), \
                 patch('application.registration.Part.BasePartFactory.createFromSequence', side_effect=parts):
                result = service.registerSequences('test', ['a', 'b'], ['A', 'C'],
                                                   notes=['', ''], insertStartPositions=[0, 0],
                                                   insertStopPositions=[None, None], referenceIDs=['', ''])
            self.assertTrue(result.successful)
            self.assertEqual(result.IDs, [41, 42])
            self.assertEqual(len(calls), 1)
            files = FileRegistration.__new__(FileRegistration)
            files.config = self.config
            files.templateMap = {'test': [SimpleNamespace(files=[None])]}
            def register(*args):
                self.write('file import')
                result = SingleRegistrationResult(3)
                result.setSuccessful()
                return result
            files.registerFile = register
            result = files.registerFiles('test', ['a', 'b'], [{}, {}])
            self.assertTrue(result.successful)
            self.assertEqual(result.IDs, [3, 3])
            self.assertEqual(len(calls), 2)
            files.registerFiles('unsupported', ['a'], [{}])
            self.assertEqual(len(calls), 2)

    def test_ready_publication_failure_leaves_retryable_state(self):
        original = RelationshipIndex.writeState
        def writeState(index, status, generation):
            if status == 'ready':
                raise OSError('ready publication failure')
            return original(index, status, generation)
        with self.assertLogs('infrastructure.relationship.Index', level='ERROR'):
            with patch.object(RelationshipIndex, 'writeState', new=writeState):
                self.assertEqual(self.write('persisted'), 3)
        self.assertEqual(self.state(), 'rebuild-failed')
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('part', 3, 'direct-records')
        self.write()
        self.assertEqual(self.state(), 'ready')

    def test_failure_before_source_io_prevents_source_call(self):
        before = self.repositories['part'].retrieveByID(3).name
        with patch.object(RelationshipIndex, 'writeState', side_effect=OSError('cannot invalidate')):
            with self.assertRaisesRegex(OSError, 'cannot invalidate'):
                self.write('must not persist')
        self.assertEqual(self.repositories['part'].retrieveByID(3).name, before)
        self.write()
        self.assertEqual(self.state(), 'ready')


if __name__ == '__main__':
    unittest.main()
