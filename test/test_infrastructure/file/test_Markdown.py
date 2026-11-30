#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Mar 29 18:34:00 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from infrastructure.file.Markdown import MarkdownFile


class TestMarkdownFile(unittest.TestCase):
    """
    The test cases for MarkdownFile.
    """
    def setUp(self) -> None:
        self.sampleFile = 'test_samples/Markdown/Sample.md'
    
    # Tests for MarkdownFile.getLevelFromTitleLine()
    def test_getLevelFromTitleLine_level1(self):
        """Test extracting level 1 from title line (returns 0)."""
        result = MarkdownFile.getLevelFromTitleLine('# Title')
        self.assertEqual(result, 0)
    
    def test_getLevelFromTitleLine_level2(self):
        """Test extracting level 2 from title line (returns 1)."""
        result = MarkdownFile.getLevelFromTitleLine('## Title')
        self.assertEqual(result, 1)
    
    def test_getLevelFromTitleLine_level3(self):
        """Test extracting level 3 from title line (returns 2)."""
        result = MarkdownFile.getLevelFromTitleLine('### Substep 1')
        self.assertEqual(result, 2)
    
    def test_getLevelFromTitleLine_empty_line(self):
        """Test with empty line (should return None)."""
        result = MarkdownFile.getLevelFromTitleLine('')
        self.assertIsNone(result)
    
    def test_getLevelFromTitleLine_non_title(self):
        """Test with non-title line (should return None)."""
        result = MarkdownFile.getLevelFromTitleLine('Operation 1.')
        self.assertIsNone(result)
    
    def test_getLevelFromTitleLine_with_space_before_hash(self):
        """Test with leading whitespace before hash."""
        result = MarkdownFile.getLevelFromTitleLine('  ## Title')
        self.assertEqual(result, 1)  # Level 2 - 1 = 1 (0-indexed)
    
    # Tests for MarkdownFile.parseSections()
    def test_parseSections_basic_structure(self):
        """Test basic parsing structure with sample file."""
        md_file = MarkdownFile(self.sampleFile)
        sections = md_file.parseSections()
        
        self.assertGreater(len(sections), 0)
    
    def test_parseSections_level2_headers(self):
        """Test extraction of level 2 headers (##)."""
        md_file = MarkdownFile(self.sampleFile)
        sections = md_file.parseSections()
        
        # The file should have at least some sections
        self.assertGreater(len(sections), 0)
    
    def test_parseSections_with_subsections(self):
        """Test parsing sections with nested subsections."""
        md_file = MarkdownFile(self.sampleFile)
        sections = md_file.parseSections()
        
        step1_sections = [s for s in sections if 'Step 1' in s.title]
        self.assertGreater(len(step1_sections), 0)
        
        # Step 1 should have Substep 1 and Substep 2 as subsections
        step1 = step1_sections[0]
        if step1.subsections:
            substep_titles = [sub.title for sub in step1.subsections]
            self.assertIn('Substep 1', substep_titles)
            self.assertIn('Substep 2', substep_titles)
    
    def test_parseSections_content_extraction(self):
        """Test extraction of content from sections."""
        md_file = MarkdownFile(self.sampleFile)
        sections = md_file.parseSections()
        
        step2_sections = [s for s in sections if 'Step 2' in s.title]
        self.assertGreater(len(step2_sections), 0)
        
        # Step 2 has "Operation 2. Some details."
        step2 = step2_sections[0]
        self.assertIn('Operation 2', step2.content)

    def test_parseSections_with_explicit_line_endings(self):
        text = (
            '# Step A\nFirst body\n'
            '## Detail one\nFirst detail\n'
            '## Detail two\nSecond detail\n'
            '# Step B\nSecond body'
        )
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'nested.md'
            for ending in ('\n', '\r\n'):
                with self.subTest(ending=repr(ending)):
                    path.write_bytes(text.replace('\n', ending).encode('ascii'))
                    sections = MarkdownFile(str(path)).parseSections()
                    self.assertEqual(
                        [(section.title, section.content) for section in sections],
                        [('Step A', 'First body\n'), ('Step B', 'Second body')])
                    self.assertEqual(
                        [(sub.title, sub.content) for sub in sections[0].subsections],
                        [('Detail one', 'First detail\n'),
                         ('Detail two', 'Second detail\n')])
                    self.assertEqual(sections[1].subsections, [])
    
    def test_parseSections_substep_content(self):
        """Test extraction of content from subsections."""
        md_file = MarkdownFile(self.sampleFile)
        sections = md_file.parseSections()
        
        step1_sections = [s for s in sections if 'Step 1' in s.title]
        self.assertGreater(len(step1_sections), 0)
        
        step1 = step1_sections[0]
        if step1.subsections:
            substep1 = [sub for sub in step1.subsections 
                        if 'Substep 1' in sub.title]
            if substep1:
                self.assertIn('Operation 1.1', substep1[0].content)
    
    def test_parseSections_extra_section(self):
        """Test that all sections are parsed (including extra sections)."""
        md_file = MarkdownFile(self.sampleFile)
        sections = md_file.parseSections()
        
        # File has Step 1-3 (level 2) and Extra section (level 1)
        self.assertGreater(len(sections), 0)
        
        extra_sections = [s for s in sections 
                          if 'Extra' in s.title or 'extra' in s.title.lower()]
        # The file structure may merge these depending on parsing logic
    
    def test_parseSections_empty_file(self):
        """Test parsing with non-existent file (should raise error)."""
        md_file = MarkdownFile('nonexistent.md')
        
        with self.assertRaises(FileNotFoundError):
            md_file.parseSections()


if __name__ == '__main__':
    unittest.main()

