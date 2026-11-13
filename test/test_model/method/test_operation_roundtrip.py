import tempfile
import unittest
from pathlib import Path

from model.method.Operation import BaseOperation, BaseOperatingStep
from model.method.OperationFactory import BaseOperationFactory


class OperationTextRoundtripTests(unittest.TestCase):
    def test_unknown_escape_version_is_rejected_without_changing_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'future.md'
            description = r'$\nu \neq 0$; literal \n' + '\nNext line.'
            operation = BaseOperation([BaseOperatingStep('1. 测量', description)])
            BaseOperationFactory.dumpToDataFile(operation, str(path))
            path.write_bytes(path.read_bytes().replace(b'escapes v2', b'escapes v3'))
            original = path.read_bytes()
            with self.assertRaisesRegex(ValueError, r'Unsupported.*v3'):
                BaseOperationFactory.createFromFile(str(path))
            self.assertEqual(path.read_bytes(), original)

    def test_formula_backslashes_newlines_and_dotted_names_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / 'steps.md')
            description = r'$\nu \neq 0$; literal \n; matrix $\begin{matrix}1\\2\end{matrix}$' + '\n\nNext line.\n'
            operation = BaseOperation([BaseOperatingStep('1. 测量', description)])
            BaseOperationFactory.dumpToDataFile(operation, path)
            actual = BaseOperationFactory.createFromFile(path).steps[0]
            self.assertEqual(actual.name, '1. 测量')
            self.assertEqual(actual.description, description)

    def test_unknown_version_rejects_empty_steps_too(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'empty.md'
            BaseOperationFactory.dumpToDataFile(BaseOperation([]), str(path))
            supported = path.read_bytes()
            self.assertEqual(BaseOperationFactory.createFromFile(str(path)).steps, [])
            for version in [b'v1', b'v42']:
                with self.subTest(version=version):
                    original = supported.replace(b'escapes v2', b'escapes ' + version)
                    path.write_bytes(original)
                    with self.assertRaisesRegex(ValueError, 'Unsupported.*' + version.decode()):
                        BaseOperationFactory.createFromFile(str(path))
                    self.assertEqual(path.read_bytes(), original)

    def test_version_comments_in_step_body_are_content(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'steps.md'
            description = '<!-- GPCS operation escapes v3 -->\n' + r'Keep \nu and literal \n.'
            operation = BaseOperation([BaseOperatingStep('Example', description)])
            BaseOperationFactory.dumpToDataFile(operation, str(path))
            self.assertEqual(BaseOperationFactory.createFromFile(str(path)).steps[0].description,
                             description)
            path.write_text('## Steps\n1. Legacy\n<!-- GPCS operation escapes v3 -->\n\n',
                            encoding='utf-8')
            self.assertEqual(BaseOperationFactory.createFromFile(str(path)).steps[0].description,
                             '<!-- GPCS operation escapes v3 -->\n')

    def test_legacy_file_keeps_existing_newline_decoding(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'legacy.md'
            path.write_text('## Steps\n1. Legacy\nLine one\\nLine two\n\n', encoding='utf-8')
            step = BaseOperationFactory.createFromFile(str(path)).steps[0]
            self.assertEqual(step.name, 'Legacy')
            self.assertEqual(step.description, 'Line one\nLine two\n')
