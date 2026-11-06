import tempfile
import unittest
from types import SimpleNamespace
from infrastructure.reference.Reference import BaseReference
from infrastructure.reference.ReferenceCollection import ReferenceList
from model.part.Property import BaseProperty
from model.part.PropertyCollection import ConditionalProperty, PropertyList
from model.part.PropertyModel import BasePropertyModel
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure
from pathlib import Path
from fixtures import write_genbank, write_snapgene
from model.part.SequenceFactory import PartSequenceFactory as Factory
from model.part.Sequence import PartSequence, RegionAnnotation
from model.part.Part import BasePart
from model.part.Functionality import PromoterFunctionality
from infrastructure.config.Service import BaseServiceConfig
from application.command.Part import PartCommand
from application.query.Part import PartQuery
from application.registration.Part import PartFileRegistration
from infrastructure.file.Genbank import GenbankFile
from infrastructure.file.Snapgene import SnapgeneFile


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        (self.path/'db').mkdir()

    def imported(self, suffix='gb', **options):
        path = self.path / ('synthetic.'+suffix)
        (write_snapgene if suffix == 'dna' else write_genbank)(path, **options)
        return Factory.createFromSequenceFile(str(path), 'snapgene' if suffix == 'dna' else 'genbank', 'parent')

    def test_actual_formats_and_coordinate_contract(self):
        for suffix in ('gb', 'gbk', 'dna'):
            with self.subTest(suffix=suffix):
                seq = self.imported(suffix)
                self.assertEqual(len(seq.features), 5)
                self.assertEqual(seq.features[0]['segments'], [dict(start=10, stop=16)])
                self.assertEqual(seq.features[0]['qualifiers']['note'], ['one','two'])
                self.assertEqual(seq.features[1]['label'], 'SD2')
                self.assertEqual(seq.features[1]['strand'], -1)
                self.assertEqual(len(seq.features[2]['segments']), 2)
                self.assertEqual(seq.features[3]['status'], 'partial')
                self.assertEqual(seq.features[4]['label'], 'misc_feature')
                off=Factory.createFromSequenceFile(str(self.path/('synthetic.'+suffix)), 'snapgene' if suffix=='dna' else 'genbank','parent',extraFeatureAsAnnotation=False)
                self.assertEqual(off.features, [])

    def test_compound_reverse_mapping(self):
        for suffix in ('gb','dna'):
            seq=self.imported(suffix, compound=True, reverse=True)
            self.assertEqual(seq.features[0]['segments'], [dict(start=44,stop=50)])
            self.assertEqual(seq.features[0]['strand'], -1)
            self.assertEqual(seq.features[2]['segments'], [dict(start=55,stop=58),dict(start=20,stop=25)])
            self.assertEqual(len(seq.sequence),60)

    def test_fuzzy_not_verified(self):
        seq=self.imported(uncertain=True)
        self.assertEqual(seq.features[-1]['status'],'unverified')

    def test_legacy_and_modern_roundtrip(self):
        old=PartSequence.fromDict(dict(sequence='ACGT'*8, regions=[dict(start=1,stop=4,text='old')]))
        self.assertEqual(old.features[0]['status'],'unverified')
        self.assertEqual(old.features[0]['coordinateSystem'],'unknown')
        self.assertEqual(PartSequence.fromDict(old.toDict()).toDict(),old.toDict())
        seq=self.imported()
        copy=PartSequence.fromDict(seq.toDict())
        self.assertEqual(copy.toDict(),seq.toDict())
        self.assertTrue(all('sequenceSha256' not in f and 'id' not in f for f in copy.features))
        copy.replace('a c g t'*20)
        self.assertEqual(copy.toDict(),seq.toDict())
        copy.replace('ACGT')
        self.assertTrue(all(f['status']=='stale' for f in copy.features))
        self.assertEqual(copy.regions,())
        self.assertEqual(copy.annotationHistory[0]['sequence'],seq.sequence)

    def test_legacy_parser_contract(self):
        from Bio import SeqIO
        for suffix, Parser in [('gb',GenbankFile),('dna',SnapgeneFile)]:
            seq=self.imported(suffix)
            features=Parser(str(self.path/('synthetic.'+suffix))).getSequencesByQualifier('SD1')[0].features
            self.assertEqual(features[0].direction,'+')
            self.assertEqual((features[0].location[0].start, features[0].location[0].stop),(11,16))
            self.assertEqual(len(features[0].sequence),6)

    def test_repository_command_and_query(self):
        config=BaseServiceConfig(str(self.path/'db'))
        command=PartCommand(config)
        seq=self.imported()
        part=BasePart(None,PromoterFunctionality('Promoter'),name='synthetic',sequence=seq)
        prop=BaseProperty('synthetic',BaseMeasure('signal',2,'AU'),calibrationID=7)
        part.functionality.models=[BasePropertyModel('synthetic',[
            ConditionalProperty('synthetic',{BaseEnvironment():PropertyList({prop})})])]
        part.references=ReferenceList([BaseReference('fixture','synthetic')])
        ID=command.repository.deposit(part)
        before=command.repository.retrieveByID(ID)
        command.update(ID,{7:'new note'})
        command.update(ID,{1:'renamed',2:'Promoter',3:'acgt '*20,4:0,5:0,6:None,7:'full form'})
        fresh=PartCommand(config).repository.retrieveByID(ID)
        self.assertEqual(fresh.sequence.toDict(),seq.toDict())
        self.assertEqual(fresh.references,before.references)
        self.assertEqual(fresh.ID,ID)
        self.assertEqual([prop.value.value for model in fresh.functionality.models for group in model.getAllProperties() if group.name=='synthetic' for prop in group.getAll()][0],2)
        command.update(ID,{3:'ACGT'*19})
        changed=PartCommand(config).repository.retrieveByID(ID)
        self.assertEqual(changed.sequence.regions,())
        self.assertEqual(changed.sequence.annotationHistory[0]['features'],seq.features)
        self.assertEqual(changed.references,before.references)
        self.assertEqual([prop.calibrationID for model in changed.functionality.models for group in model.getAllProperties() if group.name=='synthetic' for prop in group.getAll()][0],7)
        view=PartQuery(config).viewDetail(ID)
        self.assertEqual(view.sequence.features, changed.sequence.features)
        self.assertEqual(view.sequence.sequence, changed.sequence.sequence)

    def test_registration_upload_link(self):
        config=BaseServiceConfig(str(self.path/'db'))
        service=PartFileRegistration(config)
        service.templateMap['Genbank']=[SimpleNamespace(metadata=[])]
        path=write_genbank(self.path/'source.gbk')
        result=service.registerFileCombination('Genbank',[str(path)],{1:'parent',3:'promoter'},sourceUploadID='test-upload')
        self.assertGreater(result.ID,0,result.message)
        loaded=service.repository.retrieveByID(result.ID)
        self.assertEqual(loaded.sequence.sourceFiles[0]['uploadID'],'test-upload')
        self.assertTrue(all(f['source']['uploadID']=='test-upload' for f in loaded.sequence.features))

    def test_unknown_snapgene_direction(self):
        from struct import pack, unpack
        path=write_snapgene(self.path/'unknown.dna')
        data=path.read_bytes()
        packets=[]
        cursor=0
        while cursor<len(data):
            kind,size=unpack('>BI',data[cursor:cursor+5])
            content=data[cursor+5:cursor+5+size]
            if kind==10:
                content=content.replace(b'directionality="1"', b'directionality="0"')
            packets.append(pack('>BI',kind,len(content))+content)
            cursor+=5+size
        path.write_bytes(b''.join(packets))
        seq=Factory.createFromSequenceFile(str(path),'snapgene','parent')
        self.assertEqual(seq.features[0]['strand'],0)
        self.assertEqual(seq.features[0]['status'],'unverified')
        self.assertEqual(seq.features[0]['source']['rawFormatMetadata']['directionality'],'0')

    def test_old_two_regions_survive_command_reload(self):
        config=BaseServiceConfig(str(self.path/'db'))
        command=PartCommand(config)
        seq=PartSequence('ACGT'*8,regions=[RegionAnnotation(1,4,'SD1'),RegionAnnotation(8,12,'SD2')])
        ID=command.repository.deposit(BasePart(None,PromoterFunctionality(),name='legacy',sequence=seq))
        command.update(ID,{7:'note'})
        command.update(ID,{3:'acgt '*8})
        restored=PartCommand(config).repository.retrieveByID(ID)
        self.assertEqual([r.text for r in restored.sequence.regions],['SD1','SD2'])
        self.assertTrue(all(f['status']=='unverified' for f in restored.sequence.features))

    def test_imported_annotation_edits_survive_repository_and_query(self):
        config = BaseServiceConfig(str(self.path / 'db'))
        repository = PartCommand(config).repository
        for suffix in ('gbk', 'dna'):
            with self.subTest(suffix=suffix):
                seq = self.imported(suffix, compound=True, reverse=True, uncertain=True)
                original = seq.toDictWithoutHistory()
                target = next(f for f in seq.features if len(f['segments']) == 2)
                ID = repository.deposit(BasePart(None, PromoterFunctionality(),
                    name='synthetic-' + suffix, sequence=seq))
                part = repository.retrieveByID(ID)
                part.sequence.editAnnotation(seq.features.index(target), expectedFeature=target, label='edited fixture')
                part.sequence.removeAnnotation(0, expectedFeature=seq.features[0])
                repository.deposit(part)
                restored = repository.retrieveByID(ID).sequence
                view = PartQuery(config).viewDetail(ID).sequence
                self.assertEqual(restored.annotationHistory[0], original)
                self.assertEqual(view.features, restored.features)
                self.assertEqual(view.sourceFiles, original['sourceFiles'])
                updated = next(f for f in view.features if f['label'] == 'edited fixture')
                self.assertEqual(updated['label'], 'edited fixture')
                self.assertEqual(updated['source'], target['source'])
                self.assertEqual(updated['segments'], target['segments'])
                self.assertEqual(updated['strand'], target['strand'])
                self.assertEqual([f for f in view.features if f['status'] != 'imported'],
                                 [f for f in original['features'] if f['status'] != 'imported'])
                self.assertIsInstance(view.regions, list)
                self.assertEqual([(r.start, r.stop) for r in view.regions
                                  if r.annotation == 'edited fixture'], [(55, 58), (20, 25)])
