"""Bounded PDF extraction (core.document_extraction); fixture-only, no host access.

Moved 2026-10-01 from the agents repository (tests/consolidation/test_artifacts.py,
class ExtractionTests) with Agent Core. Needs reportlab, pypdf and pdfplumber
(requirements-test.txt). Linux-only, like the original fixture.
"""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
AGENT_CORE = Path(__file__).resolve().parents[1]  # personal-crew/lib/agent-core
sys.path.insert(0, str(AGENT_CORE))
from core.document_extraction import extract


@unittest.skipUnless(sys.platform == "linux", "Linux bounded extraction fixture")
class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.pdf=self.root/'fixture.pdf'
        from reportlab.pdfgen import canvas
        doc=canvas.Canvas(str(self.pdf))
        for page in range(1,4):
            doc.drawString(72,720,f'Page {page}: known synthetic fixture text.')
            doc.showPage()
        doc.save()

    def test_real_text_extraction_and_page_provenance(self):
        result=extract(self.pdf,self.root,page_count=3)
        self.assertEqual(result['status'],'extracted')
        self.assertTrue(result['coverage_complete'])
        self.assertEqual([p['page'] for p in result['pages']],[1,2,3])
        self.assertIn('Page 2:',result['pages'][1]['text'])
        self.assertEqual(result['source_sha256'],hashlib.sha256(self.pdf.read_bytes()).hexdigest())

    def test_window_does_not_claim_complete_coverage(self):
        result=extract(self.pdf,self.root,first_page=2,page_count=1)
        self.assertFalse(result['coverage_complete']);self.assertEqual(len(result['pages']),1)

    def test_real_table_parser_reports_no_tables_honestly(self):
        result=extract(self.pdf,self.root,mode='tables',page_count=3)
        self.assertEqual(result['status'],'partial');self.assertFalse(result['coverage_complete'])

    def test_image_and_ocr_are_unavailable_without_provider(self):
        for mode in ('image','ocr'):
            result=extract(self.pdf,self.root,mode=mode)
            self.assertEqual(result['status'],'unavailable');self.assertFalse(result['coverage_complete'])

    def test_bad_file_and_bounds(self):
        bad=self.root/'bad.pdf';bad.write_text('not PDF')
        self.assertEqual(extract(bad,self.root)['status'],'failed')
        with self.assertRaises(ValueError):extract(self.pdf,self.root,page_count=51)
        with self.assertRaises(ValueError):extract(self.pdf,self.root/'missing')

if __name__ == '__main__':
    unittest.main()
