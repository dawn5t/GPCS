import tempfile
import unittest
from pathlib import Path

from model.method.Operation import BaseOperation, BaseOperatingStep
from model.method.OperationFactory import BaseOperationFactory


class OperationTextRoundtripTests(unittest.TestCase):
    def test_formula_backslashes_newlines_and_dotted_names_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / 'steps.md')
            description = r'$\nu \neq 0$; literal \n; matrix $\begin{matrix}1\\2\end{matrix}$' + '\n\nNext line.\n'
            operation = BaseOperation([BaseOperatingStep('1. 测量', description)])
            BaseOperationFactory.dumpToDataFile(operation, path)
            actual = BaseOperationFactory.createFromFile(path).steps[0]
            self.assertEqual(actual.name, '1. 测量')
            self.assertEqual(actual.description, description)

    def test_legacy_file_keeps_existing_newline_decoding(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'legacy.md'
            path.write_text('## Steps\n1. Legacy\nLine one\\nLine two\n\n', encoding='utf-8')
            step = BaseOperationFactory.createFromFile(str(path)).steps[0]
            self.assertEqual(step.name, 'Legacy')
            self.assertEqual(step.description, 'Line one\nLine two\n')
