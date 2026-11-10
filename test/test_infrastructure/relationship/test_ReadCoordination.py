"""Public relationship queries and writes coordinate across independent processes."""
import json
import os
import queue
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from application.maintenance.RebuildRelationships import rebuildRelationships
from application.query.Relationship import RelationshipQuery, RelationshipIndexUnavailable
from model.relationship.Maintenance import createRelationshipIndex
from infrastructure.relationship.Index import RelationshipIndex
from test_infrastructure.relationship.fixtures import makeDataset


CHILD = r'''
import json,sys
from pathlib import Path
from unittest.mock import patch
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.database.StaticResource import PartDB
from model.part.PartRepository import BasePartRepository
from application.maintenance.RelationshipBatch import relationshipBatch
from application.query.Relationship import RelationshipQuery

root, mode = sys.argv[1:]
config = BaseServiceConfig(staticResourcePath=root)
query = RelationshipQuery(config)
repo = BasePartRepository(PartDB(config.staticResource))
if mode == 'hold-reader':
    original = Path.read_text
    def paused(path, *args, **kwargs):
        if path == Path(root)/'.relationships/state.json':
            print('locked', flush=True)
            sys.stdin.readline()
        return original(path, *args, **kwargs)
    with patch.object(Path, 'read_text', new=paused):
        result = query.view('context',1,'structural-parts')
elif mode in ('writer','hold-writer'):
    print('started', flush=True)
    with relationshipBatch(config,eager=True):
        part = repo.retrieveByID(3)
        part.name = 'Published replacement'
        repo.deposit(part)
        if mode == 'hold-writer':
            print('locked', flush=True)
            sys.stdin.readline()
    result = query.view('context',1,'structural-parts')
else:
    result = query.view('context',1,'structural-parts')
print(json.dumps(result), flush=True)
'''


class ReadCoordinationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.config, self.repositories = makeDataset(self.directory.name)
        rebuildRelationships(self.config)
        self.query = RelationshipQuery(self.config)
        self.index = createRelationshipIndex(self.config.staticResource)

    def start(self, mode):
        paths = [str(Path(__file__).resolve().parents[3]/'src'),
                 str(Path(__file__).resolve().parents[2])] + sys.path
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE='1')
        process = subprocess.Popen([sys.executable,'-B','-c',CHILD,self.directory.name,mode],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                   text=True,env=env)
        self.addCleanup(self.finish,process)
        return process

    @staticmethod
    def finish(process):
        if process.poll() is None:
            process.terminate()
        try:
            process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate(timeout=5)

    def expect_marker(self, process, expected):
        output = queue.Queue()
        threading.Thread(target=lambda: output.put(process.stdout.readline()), daemon=True).start()
        try:
            line = output.get(timeout=15)
        except queue.Empty:
            self.finish(process)
            self.fail('Child did not reach ' + expected)
        self.assertEqual(line.strip(), expected)

    def result(self, process, release=False):
        output, errors = process.communicate(input='\n' if release else None,timeout=15)
        self.assertEqual(process.returncode,0,errors)
        return json.loads(output.splitlines()[-1])

    def test_another_process_can_query_while_first_query_is_still_open(self):
        first = self.start('hold-reader')
        self.expect_marker(first, 'locked')
        second = self.start('reader')
        actual = self.result(second)
        self.assertEqual(actual['counts']['structuralParts'],3)
        self.assertIsNone(first.poll())
        self.assertEqual(self.result(first,True)['indexVersion'],actual['indexVersion'])

    def test_writer_waits_for_open_query_before_changing_source(self):
        reader = self.start('hold-reader')
        self.expect_marker(reader, 'locked')
        writer = self.start('writer')
        self.expect_marker(writer, 'started')
        with self.assertRaises(subprocess.TimeoutExpired):
            writer.wait(timeout=.2)
        self.assertEqual(self.repositories['part'].retrieveByID(3).name,'Part 3')
        old = self.result(reader,True)
        new = self.result(writer)
        self.assertNotEqual(old['indexVersion'],new['indexVersion'])
        self.assertEqual(new['items'][0]['partName'],'Published replacement')

    def test_query_rejects_while_writer_is_open_then_observes_publication(self):
        writer = self.start('hold-writer')
        self.expect_marker(writer, 'started')
        self.expect_marker(writer, 'locked')
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('context',1,'structural-parts')
        expected = self.result(writer,True)
        self.assertEqual(self.query.view('context',1,'structural-parts'),expected)

    def test_reader_process_termination_releases_writer(self):
        reader = self.start('hold-reader')
        self.expect_marker(reader, 'locked')
        reader.terminate(); reader.communicate(timeout=10)
        self.assertEqual(self.result(self.start('writer'))['items'][0]['partName'],
                         'Published replacement')

    def test_failed_query_releases_coordination_for_later_write(self):
        original = Path.read_text
        def fail_state(path,*args,**kwargs):
            if path == self.index.stateFile:
                raise OSError('injected state read failure')
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',new=fail_state):
            with self.assertRaises(RelationshipIndexUnavailable):
                self.query.view('context',1,'structural-parts')
        self.assertEqual(self.result(self.start('writer'))['items'][0]['partName'],
                         'Published replacement')

    def test_missing_coordination_file_is_not_created_by_query(self):
        self.index.lockFile.unlink()
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('context',1,'structural-parts')
        self.assertFalse(self.index.lockFile.exists())

    def test_wal_coordination_rejects_reads_and_writes_without_changing_source(self):
        connection = sqlite3.connect(self.index.lockFile)
        try:
            self.assertEqual(connection.execute('PRAGMA journal_mode=WAL').fetchone()[0],'wal')
        finally:
            connection.close()
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('context',1,'structural-parts')
        part = self.repositories['part'].retrieveByID(3)
        part.name = 'Must not be saved'
        with self.assertRaises(RelationshipIndexUnavailable):
            self.repositories['part'].deposit(part)
        self.assertEqual(self.repositories['part'].retrieveByID(3).name,'Part 3')
        connection = sqlite3.connect(self.index.lockFile)
        try:
            self.assertEqual(connection.execute('PRAGMA journal_mode').fetchone()[0],'wal')
        finally:
            connection.close()

    def test_corrupt_coordination_does_not_modify_source(self):
        self.index.lockFile.write_bytes(b'not a sqlite database')
        with self.assertRaises(RelationshipIndexUnavailable):
            self.query.view('context',1,'structural-parts')
        part = self.repositories['part'].retrieveByID(3)
        part.name = 'Must not be saved'
        with self.assertRaises(RelationshipIndexUnavailable):
            self.repositories['part'].deposit(part)
        self.assertEqual(self.repositories['part'].retrieveByID(3).name,'Part 3')


if __name__ == '__main__':
    unittest.main()
