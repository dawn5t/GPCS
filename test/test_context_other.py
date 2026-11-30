from pathlib import Path
import tempfile
import unittest

from application.query.Context import ContextQuery
from infrastructure.config.Service import BaseServiceConfig
from model.context.ContextFactory import BaseContextFactory
from test_infrastructure.annotations.fixtures import write_genbank


class OtherContextRoundTripTests(unittest.TestCase):
    def test_other_keeps_generic_features_after_save_and_reload(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = write_genbank(root / 'source.gb')
            context = BaseContextFactory.createFromSequenceFile(str(source), 'genbank', 'other',
                                                               'Synthetic host', 'Other context')
            repository = ContextQuery(BaseServiceConfig(staticResourcePath=folder)).repository
            ID = repository.deposit(context)
            restored = repository.retrieveByID(ID)
            self.assertEqual(restored.contextType, 'other')
            self.assertEqual(restored.host, 'Synthetic host')
            self.assertEqual(restored.name, 'Other context')
            self.assertEqual(restored.unit.unitType, 'other')
            self.assertEqual(len(restored.unit.children), 6)
            self.assertEqual(restored.unit.children[0].name, 'parent')
            self.assertIn('SD1', [child.name for child in restored.unit.children])
