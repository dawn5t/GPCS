#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 21:35:01 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import os
import shutil
import tempfile
import unittest
from model.method.Method import BaseMethod
from model.method.MethodFactory import BaseMethodFactory


class TestBaseMethodFactory(unittest.TestCase):
    """
    The test cases for BaseMethodFactory.
    """
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Tests for createFromOperatingSteps()
    def test_create_from_empty_steps(self):
        """Test creating method with empty step lists."""
        method = BaseMethodFactory.createFromOperatingSteps([], [])
        
        self.assertIsInstance(method, BaseMethod)
        self.assertEqual(method.ID, 0)
        self.assertEqual(method.name, '')
        self.assertEqual(len(method.operation.steps), 0)
    
    def test_create_from_single_step(self):
        """Test creating method with one step."""
        names = ['Prepare reagents']
        descriptions = ['Mix buffer and enzyme solution.']
        
        method = BaseMethodFactory.createFromOperatingSteps(names,descriptions)
        
        self.assertIsInstance(method, BaseMethod)
        self.assertEqual(len(method.operation.steps), 1)
        self.assertEqual(method.operation.steps[0].name, 'Prepare reagents')
        self.assertEqual(method.operation.steps[0].description, 
                        'Mix buffer and enzyme solution.')
    
    def test_create_from_multiple_steps(self):
        """Test creating method with multiple steps."""
        names = [
            'Step 1',
            'Step 2',
            'Step 3'
        ]
        descriptions = [
            'First operation to perform.',
            'Second operation to perform.',
            'Third and final operation.'
        ]
        
        method = BaseMethodFactory.createFromOperatingSteps(names,descriptions)
        
        self.assertEqual(len(method.operation.steps), 3)
        self.assertEqual(method.operation.steps[0].name, 'Step 1')
        self.assertEqual(method.operation.steps[1].name, 'Step 2')
        self.assertEqual(method.operation.steps[2].name, 'Step 3')
    
    def test_create_from_steps_preserves_order(self):
        """Test that step order is preserved."""
        names = ['First', 'Second', 'Third']
        descriptions = ['Desc1', 'Desc2', 'Desc3']
        
        method = BaseMethodFactory.createFromOperatingSteps(names,descriptions)
        
        self.assertEqual(method.operation.steps[0].name, 'First')
        self.assertEqual(method.operation.steps[1].name, 'Second')
        self.assertEqual(method.operation.steps[2].name, 'Third')
    
    def test_create_from_steps_mismatch_length_truncates(self):
        """Test that mismatched list lengths truncates to shorter length."""
        names = ['Step1', 'Step2']
        descriptions = ['Desc1']
        
        method = BaseMethodFactory.createFromOperatingSteps(names,descriptions)
        
        self.assertEqual(len(method.operation.steps), 1)
        self.assertEqual(method.operation.steps[0].name, 'Step1')
    
    def test_create_from_steps_with_empty_names(self):
        """Test creating method with empty name strings."""
        names = ['', '', '']
        descriptions = ['Desc1', 'Desc2', 'Desc3']
        
        method = BaseMethodFactory.createFromOperatingSteps(names,descriptions)
        
        self.assertEqual(len(method.operation.steps), 3)
    
    def test_create_from_steps_with_empty_descriptions(self):
        """Test creating method with empty description strings."""
        names = ['Step1', 'Step2', 'Step3']
        descriptions = ['', '', '']
        
        method = BaseMethodFactory.createFromOperatingSteps(names,descriptions)
        
        self.assertEqual(len(method.operation.steps), 3)
        self.assertEqual(method.operation.steps[0].description, '')
    
    # Tests for createFromMarkdown()
    def test_create_from_markdown_empty_file(self):
        """Test creating method from empty markdown file."""
        filename = os.path.join(self.temp_dir, 'empty.md')
        with open(filename, 'w') as _:
            pass
        
        method = BaseMethodFactory.createFromMarkdown(filename)
        
        self.assertIsInstance(method, BaseMethod)
        self.assertEqual(len(method.operation.steps), 0)
    
    def test_create_from_markdown_with_sections(self):
        """Test creating method from markdown with sections."""
        filename = os.path.join(self.temp_dir, 'method.md')
        
        content = '''# Preparation Section

Measure 10mL of buffer solution.

# Incubation Section

Warm sample to 37C for 5 minutes.

# Collection Section

Gently centrifuge and collect supernatant.'''
        
        with open(filename, 'w') as f:
            f.write(content)
        
        method = BaseMethodFactory.createFromMarkdown(filename)
        
        self.assertIsInstance(method, BaseMethod)
        self.assertEqual(len(method.operation.steps), 3)
    
    def test_create_from_markdown_single_section(self):
        """Test creating method from markdown with single section."""
        filename = os.path.join(self.temp_dir, 'single_section.md')
        
        content = '''# Mix Reagents

Add 10uL of each component into the tube.'''
        
        with open(filename, 'w') as f:
            f.write(content)
        
        method = BaseMethodFactory.createFromMarkdown(filename)
        
        self.assertEqual(len(method.operation.steps), 1)
        self.assertEqual(method.operation.steps[0].name, 'Mix Reagents')
    
    def test_create_from_markdown_preserves_order(self):
        """Test that markdown section order is preserved."""
        filename = os.path.join(self.temp_dir, 'ordered.md')
        
        content = '''# First Step

Do the first thing.

# Second Step

Do the second thing.

# Third Step

Do the third thing.'''
        
        with open(filename, 'w') as f:
            f.write(content)
        
        method = BaseMethodFactory.createFromMarkdown(filename)
        
        self.assertEqual(method.operation.steps[0].name, 'First Step')
        self.assertEqual(method.operation.steps[1].name, 'Second Step')
        self.assertEqual(method.operation.steps[2].name, 'Third Step')
    
    def test_create_from_markdown_with_multiline_content(self):
        """Test creating method from markdown with multiline section content."""
        filename = os.path.join(self.temp_dir, 'multiline.md')
        
        content = '''# Detailed Procedure

Step 1: Add reagent A.
Step 2: Incubate for 5 minutes.
Step 3: Measure the absorbance.'''
        
        with open(filename, 'w') as f:
            f.write(content)
        
        method = BaseMethodFactory.createFromMarkdown(filename)
        
        self.assertEqual(len(method.operation.steps), 1)
        self.assertIn('reagent A', method.operation.steps[0].description)
    
    def test_create_from_markdown_nonexistent_file(self):
        """Test creating from nonexistent markdown file raises exception."""
        with self.assertRaises(FileNotFoundError):
            BaseMethodFactory.createFromMarkdown('/nonexistent/path/file.md')
    
    def test_create_from_markdown_with_whitespace_only_sections(self):
        """Test handling sections with only whitespace content."""
        filename = os.path.join(self.temp_dir, 'whitespace.md')
        
        content = '''# Section 1
   
   
   
# Section 2

Has content.'''
        
        with open(filename, 'w') as f:
            f.write(content)
        
        method = BaseMethodFactory.createFromMarkdown(filename)
        
        self.assertEqual(len(method.operation.steps), 2)


if __name__ == '__main__':
    unittest.main()
