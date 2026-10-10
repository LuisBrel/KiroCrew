"""Intake adapter integration; course discovery/archive setup is fixture-only.

Relocated 2026-09-30 from the agents repository (tests/consolidation) with the
Learning Protocol. Shared-PDF cases need Agent Core (kirocrew_apps
personal-crew/lib/agent-core since 2026-10-01), named by
LEARNING_PROTOCOL_AGENT_CORE; without it they skip.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from host_caps import symlink_to
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
AGENT_CORE=os.environ.get('LEARNING_PROTOCOL_AGENT_CORE','')
SHARED_RUNTIME=bool(AGENT_CORE) and (Path(AGENT_CORE)/'core/document_extraction.py').is_file()
if SHARED_RUNTIME:sys.path.insert(0,AGENT_CORE)


def load_intake(portable=False):
    owner=ROOT/'skills/study-pack/runtime' if portable else ROOT/'learning-protocol'
    namespace=types.ModuleType('tools');namespace.__path__=[str(owner/'tools')]
    gen=types.ModuleType('tools.gen_utils')
    gen.get_assets_dir=lambda slug:None;gen.get_course_path=lambda slug:None;gen.list_available_courses=lambda:[]
    gen.resolve_course_dir=lambda value:value;gen.default_pack_dir=lambda value:value;gen.pack_assets_dir=lambda value:value
    archives=types.ModuleType('tools.archive_sources')
    archives.GENERATED_DIRS=set();archives.GENERATED_FILES=set();archives.materialize_archive=lambda path,out:[]
    context=patch.dict(sys.modules, {'tools':namespace,'tools.gen_utils':gen,'tools.archive_sources':archives})
    context.start()
    spec=importlib.util.spec_from_file_location('course_intake_fixture',owner/'tools/course_intake.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module,context


class LearningExtractionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.course=self.root/'course';self.course.mkdir();self.output=self.root/'out'
        self.intake,context=load_intake();self.addCleanup(context.stop)
        self.intake.get_course_path=lambda slug:self.course
    def pdf(self, pages=2, blank=False):
        from reportlab.pdfgen import canvas
        path=self.course/'source.pdf';doc=canvas.Canvas(str(path))
        for number in range(1,pages+1):
            if not blank:doc.drawString(72,720,f'Teaching fixture page {number}.')
            doc.showPage()
        doc.save();return path
    @unittest.skipUnless(sys.platform=='linux' and SHARED_RUNTIME,'Linux worker integration with Agent Core')
    def test_canonical_shared_intake_retains_hash_and_pages(self):
        path=self.pdf();result=self.intake.build_intake('demo',self.output,pdf_backend='shared')
        entry=result['sources'][0]
        self.assertEqual(result['summary']['errors'],0);self.assertEqual(entry['status'],'extracted')
        self.assertTrue(entry['coverage_complete']);self.assertFalse(entry['semantic_verification'])
        self.assertEqual(entry['extraction_source_sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(entry['extraction_receipt']['total_pages'],2)
        self.assertIn('Teaching fixture page 2.',(self.output/'corpus.md').read_text())
    @unittest.skipUnless(sys.platform=='linux' and SHARED_RUNTIME,'Linux worker integration with Agent Core')
    def test_page_window_stays_partial_in_final_manifest(self):
        self.pdf(52);result=self.intake.build_intake('demo',self.output,pdf_backend='shared')
        self.assertEqual(result['summary']['partial_extractions'],1)
        self.assertEqual(result['summary']['extracted'],0);self.assertFalse(result['sources'][0]['coverage_complete'])
        self.assertEqual(result['sources'][0]['extraction_receipt']['total_pages'],52)
    @unittest.skipUnless(sys.platform=='linux' and SHARED_RUNTIME,'Linux worker integration with Agent Core')
    def test_portable_adapter_uses_same_in_repo_runtime(self):
        intake,context=load_intake(True)
        try:
            intake.get_course_path=lambda slug:self.course
            self.pdf();result=intake.build_intake('demo',self.output,pdf_backend='shared')
        finally:
            context.stop()
        self.assertEqual(result['sources'][0]['extractor'],'agent-core-bounded-pdf')
        self.assertTrue(result['sources'][0]['coverage_complete'])
    def test_missing_shared_runtime_does_not_fallback_silently(self):
        from tools import pdf_intake_adapter as adapter
        self.pdf()
        with patch.object(adapter,'canonical_runtime',side_effect=RuntimeError('unavailable')),patch.object(self.intake,'_extract_pdf') as fallback:
            result=self.intake.build_intake('demo',self.output,pdf_backend='shared')
        self.assertEqual(result['summary']['errors'],1);fallback.assert_not_called()
    def test_partial_result_is_not_overwritten_by_text_presence(self):
        from tools import pdf_intake_adapter as adapter
        path=self.pdf();digest=hashlib.sha256(path.read_bytes()).hexdigest()
        extra={'status':'partial_extraction','coverage_complete':False,'extraction_source_sha256':digest,'extraction_receipt':{'status':'partial'}}
        with patch.object(adapter,'extract_shared_pdf',return_value=('Partial text retained.',extra)):
            result=self.intake.build_intake('demo',self.output,pdf_backend='shared')
        self.assertEqual(result['sources'][0]['status'],'partial_extraction')
        self.assertIn('Partial text retained.',(self.output/'corpus.md').read_text())
    def test_changed_extraction_source_is_rejected(self):
        from tools import pdf_intake_adapter as adapter
        self.pdf()
        with patch.object(adapter,'extract_shared_pdf',return_value=('Wrong source.',{'extraction_source_sha256':'bad'})):
            result=self.intake.build_intake('demo',self.output,pdf_backend='shared')
        self.assertEqual(result['summary']['errors'],1)
        self.assertNotIn('Wrong source.',(self.output/'corpus.md').read_text())
    def test_native_blank_pdf_does_not_count_page_marker_as_content(self):
        self.pdf(blank=True);result=self.intake.build_intake('demo',self.output)
        self.assertEqual(result['summary']['extracted'],0)
        self.assertEqual(result['summary']['partial_extractions'],1)
        self.assertEqual(result['sources'][0]['extracted_chars'],0)
    def test_symlink_source_not_read_or_hashed(self):
        private=self.root/'outside.txt';private.write_text('DO NOT INGEST')
        symlink_to(self.course/'link.txt', private)
        result=self.intake.build_intake('demo',self.output)
        self.assertEqual(result['summary']['errors'],1);self.assertIsNone(result['sources'][0]['sha256'])
        self.assertNotIn('DO NOT INGEST',(self.output/'corpus.md').read_text())
    def test_source_text_compatibility_and_unknown_backend(self):
        (self.course/'notes.txt').write_text('Ordinary source text.')
        result=self.intake.build_intake('demo',self.output)
        self.assertEqual(result['summary']['extracted'],1)
        with self.assertRaises(ValueError):self.intake.build_intake('demo',self.output,pdf_backend='invented')
    def test_shared_parts_match_without_erasing_portable_cli(self):
        import ast
        name='pdf_intake_adapter.py'
        self.assertEqual((ROOT/'learning-protocol/tools'/name).read_bytes(),(ROOT/'skills/study-pack/runtime/tools'/name).read_bytes())
        left=ast.parse((ROOT/'learning-protocol/tools/course_intake.py').read_text())
        right=ast.parse((ROOT/'skills/study-pack/runtime/tools/course_intake.py').read_text())
        functions=lambda tree:{n.name:ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef)}
        a,b=functions(left),functions(right)
        for name in ('_extract_pdf','_extract_docx','_extract_pptx','_source_within','_unreadable_entry'):
            self.assertEqual(a[name],b[name])
        portable=(ROOT/'skills/study-pack/runtime/tools/course_intake.py').read_text()
        self.assertIn('--input-dir',portable)
        self.assertIn('course_dir: Path | None = None',portable)
    def test_portable_arbitrary_folder_cli_is_preserved(self):
        intake,context=load_intake(True)
        (self.course/'notes.txt').write_text('Portable folder content.')
        try:
            with patch.object(sys,'argv',['intake','--input-dir',str(self.course),'--output-dir',str(self.output)]),patch('builtins.print'):
                self.assertEqual(intake.main(),0)
        finally:
            context.stop()
        self.assertIn('Portable folder content.',(self.output/'corpus.md').read_text())
    def test_cli_returns_nonzero_for_partial_coverage(self):
        self.pdf(blank=True)
        with patch.object(sys,'argv',['intake','demo','--output-dir',str(self.output)]),patch('builtins.print'):
            self.assertEqual(self.intake.main(),1)

if __name__=='__main__':unittest.main()
