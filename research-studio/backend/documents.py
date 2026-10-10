"""Local extraction adapter; parsed text is untrusted, never executable content."""
import base64,sys,os
from pathlib import Path
from .common import dumps,require,StudioError
from .execution import bounded_process
ROOT=Path(__file__).resolve().parent.parent


async def extract_document(filename, encoded):
    require(isinstance(filename,str) and len(filename)<=200 and '/' not in filename and '\\' not in filename,
            'invalid_filename','Expected a document filename.')
    suffix=Path(filename).suffix.lower()
    require(suffix in ('.txt','.md','.pdf'),'unsupported_document','Supported: UTF-8 .txt/.md and optional PDF text extraction.')
    require(isinstance(encoded,str) and len(encoded)<=10_666_672,'document_limit','Document exceeds the 8 MB byte limit.',413)
    try:raw=base64.b64decode(encoded,validate=True)
    except Exception:raise StudioError('invalid_document','Invalid base64 document.')
    require(len(raw)<=8_000_000,'document_limit','Document exceeds 8 MB.',413)
    if suffix=='.pdf':
        import importlib.util
        require(importlib.util.find_spec('pypdf') is not None,'pdf_unavailable','PDF text extraction requires the optional reviewed pypdf dependency. Text import still works.',503)
    result=await bounded_process([sys.executable,'-I',str(ROOT/'tools/document_worker.py')],dumps({'format':'pdf' if suffix=='.pdf' else 'text','base64':encoded}).encode(),25,env={**({'SYSTEMROOT':os.environ['SYSTEMROOT']} if 'SYSTEMROOT' in os.environ else {}),'PATH':os.defpath,'PYTHONIOENCODING':'utf-8'})
    if result['returncode']==3:
        # The worker reports a missing parser distinctly: the guard above checks the app's
        # own interpreter, while the worker runs isolated (-I) and inherits no PYTHONPATH,
        # so a dependency the app can see may be invisible to it. Blaming the document here
        # would be misleading ("images/scans are not OCR processed" has nothing to do with it).
        raise StudioError('pdf_unavailable','The isolated extraction worker cannot import the reviewed optional pypdf dependency. Install it for the interpreter that runs this app; the worker runs isolated and does not inherit PYTHONPATH.',503)
    require(result['returncode']==0,'document_refused','Text extraction failed or exceeded limits. Review the original document; images/scans are not OCR processed.',422)
    import json
    try:return json.loads(result['stdout'])
    except ValueError:raise StudioError('document_refused','Extraction returned invalid output.',422)
