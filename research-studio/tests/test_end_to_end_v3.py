"""Numerical example and the optional real PDF parser, not fixture model outputs."""
import base64
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path
import pytest
from backend.common import StudioError
from backend.documents import extract_document

ROOT=Path(__file__).resolve().parents[1]


def test_document_worker_keeps_cpu_limit_when_address_limit_is_unsupported():
    from tools.document_worker import apply_resource_limits
    class Resource:
        RLIMIT_AS='address';RLIMIT_CPU='cpu'
        calls=[]
        @classmethod
        def setrlimit(cls,limit,values):
            cls.calls.append((limit,values))
            if limit==cls.RLIMIT_AS:raise ValueError('unsupported address limit')
    apply_resource_limits(Resource)
    assert [limit for limit,_ in Resource.calls]==['address','cpu']

@pytest.mark.asyncio
async def test_complete_real_dataset_export_reruns_without_learning_credit(tmp_path):
    spec=importlib.util.spec_from_file_location('example_iris',ROOT/'tools/example_iris.py')
    example=importlib.util.module_from_spec(spec);spec.loader.exec_module(example)
    result=await example.build(tmp_path/'study-home',tmp_path/'study-export')
    assert result['execution_status']=='completed' and result['model_calls']==0
    assert result['learner_credit_awarded'] is False and result['learning_phase']==0
    run=subprocess.run([sys.executable,str(tmp_path/'study-export/tools/reproduce.py')],cwd=tmp_path/'study-export',capture_output=True,text=True,timeout=30)
    assert run.returncode==0 and 'MATCH' in run.stdout,run.stdout+run.stderr
    html=(tmp_path/'study-export/manuscript/manuscript.html').read_text()
    assert '<table' in html and '0.859259' in html and '0.333333' in html
    assert 'AI assistance' in html and '<script' not in html
    assert any(w['code']=='semantic_review_missing' for w in result['validation']['warnings'])

@pytest.mark.asyncio
async def test_actual_pdf_extraction_is_text_only_and_rejects_encryption():
    pypdf=pytest.importorskip('pypdf')
    # The worker runs isolated (-I: no user site-packages, no PYTHONPATH). A pypdf the
    # test interpreter can see may be invisible to it; that is the documented 503
    # (test_hardening covers it), not a defect this extraction test can measure.
    if subprocess.run([sys.executable,'-I','-c','import pypdf'],capture_output=True,timeout=60).returncode:
        pytest.skip('pypdf is not importable by the isolated (-I) extraction worker on this host.')
    from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
    writer=pypdf.PdfWriter();page=writer.add_blank_page(width=300,height=200)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 20 100 Td (Known text only. No scientific validation.) Tj ET')
    page[NameObject('/Contents')]=writer._add_object(stream)
    output=io.BytesIO();writer.write(output)
    result=await extract_document('fixture.pdf',base64.b64encode(output.getvalue()).decode())
    assert 'Known text only.' in result['pages'][0] and 'text only' in result['parser']
    writer.encrypt('never-shared');encrypted=io.BytesIO();writer.write(encrypted)
    with pytest.raises(StudioError,match='extraction failed'):
        await extract_document('encrypted.pdf',base64.b64encode(encrypted.getvalue()).decode())


@pytest.mark.asyncio
async def test_text_extraction_keeps_characters_outside_the_locale_code_page():
    # Regression (R13): with -I the worker ignored PYTHONIOENCODING, so on Windows
    # print() used cp1252 and any emoji, Greek letter or maths symbol made a
    # UTF-8 text import fail with 'Text extraction failed or exceeded limits'.
    text='Mean \u03bc = 4.0 \U0001F600, variance \u03c3\u00b2 and \u2211 x\u1d62.\n'
    result=await extract_document('note.txt',base64.b64encode(text.encode('utf-8')).decode())
    assert result['pages']==[text] and result['parser']=='UTF-8 text v1'
