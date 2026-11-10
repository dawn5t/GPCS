"""Exercise maintenance entry points as real processes on temporary datasets."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from application.maintenance.RebuildRelationships import rebuildRelationships
from application.query.Relationship import RelationshipQuery
from test_infrastructure.relationship.fixtures import makeDataset


class RelationshipCLITests(unittest.TestCase):
    commands = [
        ['-m', 'cli.rebuild_relationships'],
        ['-m', 'application.maintenance.RebuildRelationships'],
        ['-c', 'from application.maintenance.RebuildRelationships import main; main()'],
    ]

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='gpcs cli ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def runCommand(self, command, *arguments):
        return subprocess.run([sys.executable, '-B', *command, *arguments],
                              cwd=self.root, env=os.environ.copy(),
                              capture_output=True, text=True, timeout=30)

    def test_rebuild_results_match_application_and_are_queryable(self):
        config, _ = makeDataset(self.root / 'synthetic data')
        output = io.StringIO()
        with redirect_stdout(output):
            expected = rebuildRelationships(config)
        self.assertEqual(output.getvalue(), '')
        self.assertEqual(expected['status'], 'ready')
        for command in self.commands:
            with self.subTest(command=command):
                process = self.runCommand(command, '--static-path', str(self.root / 'synthetic data'))
                self.assertEqual(process.returncode, 0, process.stderr)
                result = json.loads(process.stdout)
                self.assertEqual(set(result), {'indexVersion', 'entities', 'records', 'status'})
                self.assertEqual({k: result[k] for k in ('entities', 'records', 'status')},
                                 {k: expected[k] for k in ('entities', 'records', 'status')})
                query = RelationshipQuery(config).view('part', 3, 'direct-records')
                self.assertEqual(query['indexVersion'], result['indexVersion'])
                self.assertEqual(query['counts']['directRecords'], 2)

    def test_help_has_no_index_side_effect(self):
        dataset = self.root / 'unused dataset'
        for command in self.commands:
            with self.subTest(command=command):
                process = self.runCommand(command, '--static-path', str(dataset), '--help')
                self.assertEqual(process.returncode, 0, process.stderr)
                self.assertIn('--static-path', process.stdout)
                self.assertFalse(dataset.exists())
                self.assertFalse((self.root / '.relationships').exists())

    def test_missing_and_unknown_arguments_exit_two_without_writes(self):
        dataset = self.root / 'unused dataset'
        for command in self.commands:
            for arguments in ([], ['--static-path', str(dataset), '--unknown']):
                with self.subTest(command=command, arguments=arguments):
                    process = self.runCommand(command, *arguments)
                    self.assertEqual(process.returncode, 2)
                    self.assertIn('error:', process.stderr)
                    self.assertEqual(process.stdout, '')
                    self.assertFalse(dataset.exists())
                    self.assertFalse((self.root / '.relationships').exists())

    def test_runtime_failure_is_nonzero_without_success_output(self):
        dataset = self.root / 'ordinary file'
        dataset.write_bytes(b'preserve this file')
        for command in self.commands:
            with self.subTest(command=command):
                process = self.runCommand(command, '--static-path', str(dataset))
                self.assertNotEqual(process.returncode, 0)
                self.assertEqual(process.stdout, '')
                self.assertTrue(process.stderr)
                self.assertEqual(dataset.read_bytes(), b'preserve this file')

    def test_import_does_not_parse_arguments_or_write(self):
        process = self.runCommand(['-c',
            'import application.maintenance.RebuildRelationships'], '--invalid-argument')
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stdout, '')
        self.assertEqual(process.stderr, '')
        self.assertEqual(list(self.root.iterdir()), [])
