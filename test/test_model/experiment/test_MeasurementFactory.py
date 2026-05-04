#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 16:59:50 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from model.environment.Environment import BaseEnvironment
from model.environment.EnvironmentCollection import EnvironmentList
from model.quantity.Measure import BaseMeasure
from model.quantity.MeasureCollection import MeasureList
from model.experiment.Gene import BaseGene
from model.experiment.GeneCollection import GeneList
from model.experiment.Measurement import BaseMeasurement
from model.experiment.MeasurementFactory import BaseMeasurementFactory


class TestBaseMeasurementFactory(unittest.TestCase):
    """
    The test cases for BaseMeasurementFactory.
    """
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Tests for createFromFile() - valid TSV files
    def test_create_from_file_valid_single_measurement(self):
        """Test creating a single measurement from TSV file."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\tsignal\t100\tRFU\tsampleA\t0\t0\n')
        
        genes = GeneList([BaseGene(1, {10})])
        environments = \
            EnvironmentList([BaseEnvironment({BaseMeasure('temp', 37, 'C')})])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments)
        
        self.assertEqual(len(measurements), 1)
        self.assertEqual(measurements[0].ID, 'm1')
        self.assertEqual(measurements[0].result.name, 'signal')
        self.assertEqual(measurements[0].result.value, 100)
        self.assertEqual(measurements[0].sampleID, 'sampleA')
    
    def test_create_from_file_valid_multiple_measurements(self):
        """Test creating multiple measurements from TSV file."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\tsignal\t100\tRFU\tsampleA\t0\t0\n')
            f.write('m2\tsignal\t200\tRFU\tsampleB\t1\t1\n')
        
        genes = GeneList([BaseGene(1, {10}), BaseGene(2, {20})])
        environments = EnvironmentList([
            BaseEnvironment({BaseMeasure('temp', 37)}),
            BaseEnvironment({BaseMeasure('temp', 30)})
        ])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments)
        
        self.assertEqual(len(measurements), 2)
        self.assertEqual(measurements[0].ID, 'm1')
        self.assertEqual(measurements[1].ID, 'm2')
    
    def test_create_from_file_with_extra_columns(self):
        """Test TSV with extra columns are ignored."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\textra\n')
            f.write('m1\tsignal\t100\tRFU\tsampleA\t0\t0\tignored\n')
        
        genes = GeneList([BaseGene(1, {10})])
        environments = EnvironmentList([BaseEnvironment()])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments)
        
        self.assertEqual(len(measurements), 1)
    
    def test_create_from_file_with_none_gene(self):
        """Test creating measurement with None gene."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\tsignal\t100\tRFU\tsampleA\tNone\t0\n')
        
        genes = GeneList([])
        environments = EnvironmentList([BaseEnvironment()])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments)
        
        self.assertEqual(len(measurements), 1)
        self.assertIsNone(measurements[0].gene)
    
    def test_create_from_file_with_invalid_gene_index(self):
        """Test creating measurement with invalid gene index."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\tsignal\t100\tRFU\tsampleA\t99\t0\n')
        
        genes = GeneList([BaseGene(1, {10})])
        environments = EnvironmentList([BaseEnvironment()])
        
        with self.assertRaises(IndexError):
            _ = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                      environments)
    
    def test_create_from_file_with_none_environment(self):
        """Test creating measurement with None environment."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\tsignal\t100\tRFU\tsampleA\t0\tNone\n')
        
        genes = GeneList([BaseGene(1, {10})])
        environments = EnvironmentList([])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments)
        
        self.assertEqual(len(measurements), 1)
        # When 'None' is in file, BaseMeasurement converts it to empty Env
        self.assertEqual(len(measurements[0].environment.conditions), 0)
    
    def test_create_from_file_with_measure_column(self):
        """
        Test creating measurement with measure column referencing MeasureList.
        """
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tmeasure\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\t0\tsignal\t100\tRFU\tsampleA\t0\t0\n')
        
        genes = GeneList([BaseGene(1, {10})])
        environments = EnvironmentList([BaseEnvironment()])
        measures = MeasureList([BaseMeasure('signal', 100, 'RFU')])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments, 
                                                             measures)
        
        self.assertEqual(len(measurements), 1)
        self.assertEqual(measurements[0].result.name, 'signal')
    
    # Tests for createFromFile() - invalid files
    def test_create_from_file_missing_id_column(self):
        """Test that missing ID column raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('name\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('signal\t100\tRFU\tsampleA\t0\t0\n')
        
        genes = GeneList([])
        environments = EnvironmentList([])
        
        with self.assertRaises(ValueError) as context:
            BaseMeasurementFactory.createFromFile(tsv_file,genes,environments)
        
        self.assertIn('ID', str(context.exception))
    
    def test_create_from_file_missing_name_column(self):
        """Test that missing name column raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tvalue\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\t100\tRFU\tsampleA\t0\t0\n')
        
        genes = GeneList([])
        environments = EnvironmentList([])
        
        with self.assertRaises(ValueError) as context:
            BaseMeasurementFactory.createFromFile(tsv_file,genes,environments)
        
        self.assertIn('name', str(context.exception))
    
    def test_create_from_file_missing_value_column(self):
        """Test that missing value column raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tunit\tsample\tgene\tenvironment\n')
            f.write('m1\tsignal\tRFU\tsampleA\t0\t0\n')
        
        genes = GeneList([])
        environments = EnvironmentList([])
        
        with self.assertRaises(ValueError) as context:
            BaseMeasurementFactory.createFromFile(tsv_file,genes,environments)
        
        self.assertIn('value', str(context.exception))
    
    def test_create_from_file_missing_multiple_columns(self):
        """Test that missing multiple columns raises ValueError."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tsample\n')
            f.write('m1\tsampleA\n')
        
        genes = GeneList([])
        environments = EnvironmentList([])
        
        with self.assertRaises(ValueError) as context:
            BaseMeasurementFactory.createFromFile(tsv_file,genes,environments)
        
        error_msg = str(context.exception)
        self.assertIn('name', error_msg)
        self.assertIn('value', error_msg)
        self.assertIn('unit', error_msg)
    
    def test_create_from_file_nonexistent(self):
        """Test that nonexistent file raises FileNotFoundError."""
        genes = GeneList([])
        environments = EnvironmentList([])
        
        with self.assertRaises(FileNotFoundError):
            BaseMeasurementFactory.createFromFile(
                os.path.join(self.temp_dir, 'nonexistent.tsv'), 
                genes, environments)
    
    def test_create_from_file_empty_data(self):
        """Test creating from file with only header."""
        tsv_file = os.path.join(self.temp_dir, 'measurements.tsv')
        with open(tsv_file, 'w') as f:
            f.write('ID\tname\tvalue\tunit\tsample\tgene\tenvironment\n')
        
        genes = GeneList([])
        environments = EnvironmentList([])
        
        measurements = BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                             environments)
        
        self.assertEqual(len(measurements), 0)
    
    # Tests for dumpToFile()
    def test_dump_to_data_file_creates_valid_tsv(self):
        """Test that dump creates valid TSV file."""
        gene = BaseGene(1, {10})
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100, 'RFU'), 
                            'sampleA', gene, env)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        measures, genes, environments = \
            BaseMeasurementFactory.dumpToFile(measurements, tsv_file)
        
        self.assertTrue(os.path.exists(tsv_file))
        
        with open(tsv_file, 'r') as f:
            lines = f.read().strip().split('\n')
        
        self.assertEqual(len(lines), 2)
        header_parts = lines[0].split('\t')
        self.assertIn('ID', header_parts)
        self.assertIn('measure', header_parts)
        self.assertIn('name', header_parts)
        self.assertIn('value', header_parts)
        self.assertIn('unit', header_parts)
        
        self.assertIsInstance(measures, MeasureList)
        self.assertIsInstance(genes, GeneList)
        self.assertIsInstance(environments, EnvironmentList)
    
    def test_dump_to_data_file_writes_correct_data(self):
        """Test that dump writes correct data."""
        gene = BaseGene(1, {10})
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100, 'RFU'), 
                            'sampleA', gene, env)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        _, _, _ = BaseMeasurementFactory.dumpToFile(measurements, tsv_file)
        
        with open(tsv_file, 'r') as f:
            lines = f.read().strip().split('\n')
        
        row = lines[1].split('\t')
        self.assertEqual(row[0], 'm1')
        self.assertEqual(row[1], '0')  # measure index
        self.assertEqual(row[2], 'signal')
        self.assertEqual(row[3], '100')
        self.assertEqual(row[4], 'RFU')
        self.assertEqual(row[5], 'sampleA')
    
    def test_dump_to_data_file_returns_unique_genes_envs(self):
        """Test that dump returns unique genes and environments."""
        gene1 = BaseGene(1, {10})
        gene2 = BaseGene(2, {20})
        env1 = BaseEnvironment({BaseMeasure('temp', 37)})
        env2 = BaseEnvironment({BaseMeasure('pH', 7.0)})
        
        measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100), 's1', 
                            gene1, env1),
            BaseMeasurement('m2', BaseMeasure('signal', 200), 's2', 
                            gene2, env2),
            BaseMeasurement('m3', BaseMeasure('signal', 300), 's3', 
                            gene1, env1)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        measures, genes, environments = \
            BaseMeasurementFactory.dumpToFile(measurements, tsv_file)
        
        self.assertEqual(len(genes), 2)
        self.assertEqual(len(environments), 2)
        self.assertGreaterEqual(len(measures), 1)
    
    def test_dump_to_data_file_with_none_gene(self):
        """Test dump with measurements that have None gene."""
        env = BaseEnvironment()
        measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100), 's1', 
                            None, env),
            BaseMeasurement('m2', BaseMeasure('signal', 200), 's2', 
                            None, env)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        _, genes, _ = BaseMeasurementFactory.dumpToFile(measurements, tsv_file)
        
        self.assertEqual(len(genes), 0)
        
        with open(tsv_file, 'r') as f:
            lines = f.read().strip().split('\n')
        
        for line in lines[1:]:
            row = line.split('\t')
            self.assertEqual(row[6], 'None')
    
    def test_dump_to_data_file_with_none_environment(self):
        """Test dump with measurements that have None environment."""
        gene = BaseGene(1, {10})
        measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100), 's1', 
                            gene, None)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        _, _, environments = BaseMeasurementFactory.dumpToFile(measurements, 
                                                               tsv_file)
        
        self.assertGreaterEqual(len(environments), 0)
    
    def test_dump_to_data_file_overwrites_existing(self):
        """Test that dump overwrites existing file."""
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        
        with open(tsv_file, 'w') as f:
            f.write('old_header\nm1\tsignal\t999\tRFU\tsampleA\t0\t0\n')
        
        gene = BaseGene(1, {10})
        env = BaseEnvironment()
        measurements = [BaseMeasurement('m1', BaseMeasure('signal', 100), 
                                        's1', gene, env)]
        
        BaseMeasurementFactory.dumpToFile(measurements, tsv_file)
        
        with open(tsv_file, 'r') as f:
            content = f.read()
        
        self.assertNotIn('old_header', content)
    
    def test_dump_to_data_file_empty_list(self):
        """Test dumping empty list creates header only."""
        measurements = []
        
        tsv_file = os.path.join(self.temp_dir, 'output.tsv')
        measures, genes, environments = \
            BaseMeasurementFactory.dumpToFile(measurements, tsv_file)
        
        self.assertEqual(len(genes), 0)
        self.assertEqual(len(environments), 0)
        self.assertEqual(len(measures), 0)
        
        with open(tsv_file, 'r') as f:
            content = f.read().strip()
        
        self.assertIn('ID', content)
        self.assertIn('measure', content)
    
    # Tests for round-trip (dump then load)
    def test_dump_and_load_roundtrip(self):
        """Test round-trip of dump and load."""
        gene1 = BaseGene(1, {10, 20})
        gene2 = BaseGene(2, {30})
        env1 = BaseEnvironment({BaseMeasure('temp', 37, 'C')})
        env2 = BaseEnvironment({BaseMeasure('pH', 7.5)})
        
        original_measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100, 'RFU'), 
                            'sampleA', gene1, env1),
            BaseMeasurement('m2', BaseMeasure('signal', 200, 'RFU'), 
                            'sampleB', gene2, env2)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'roundtrip.tsv')
        measures, genes, environments = \
            BaseMeasurementFactory.dumpToFile(original_measurements, tsv_file)
        
        loaded_measurements = \
            BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                  environments, measures)
        
        self.assertEqual(len(loaded_measurements), len(original_measurements))
        for i, exp in enumerate(original_measurements):
            act = loaded_measurements[i]
            self.assertEqual(act.ID, exp.ID)
            self.assertEqual(act.result.name, exp.result.name)
            self.assertEqual(act.result.value, exp.result.value)
            self.assertEqual(act.result.unit, exp.result.unit)
    
    def test_dump_and_load_roundtrip_with_none_gene(self):
        """Test round-trip with None gene."""
        env = BaseEnvironment({BaseMeasure('temp', 37)})
        
        original_measurements = [
            BaseMeasurement('m1', BaseMeasure('signal', 100, 'RFU'), 
                            'sampleA', None, env),
            BaseMeasurement('m2', BaseMeasure('signal', 200, 'RFU'), 
                            'sampleB', None, env)
        ]
        
        tsv_file = os.path.join(self.temp_dir, 'roundtrip.tsv')
        measures, genes, environments = \
            BaseMeasurementFactory.dumpToFile(original_measurements, tsv_file)
        
        loaded_measurements = \
            BaseMeasurementFactory.createFromFile(tsv_file, genes, 
                                                  environments, measures)
        
        self.assertEqual(len(loaded_measurements), 2)
        self.assertIsNone(loaded_measurements[0].gene)
        self.assertIsNone(loaded_measurements[1].gene)


if __name__ == '__main__':
    unittest.main()
