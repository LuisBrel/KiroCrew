"""Thin in-repository adapter to the canonical Agent Core PDF worker.

This is not a second extractor. A portable install without Agent Core reports
unavailable for shared mode; it never installs or copies a runtime implicitly.
Agent Core lives in the separate ``agents`` repository; point
LEARNING_PROTOCOL_AGENT_CORE at its ``tools/agent-core`` directory to enable
shared mode. Without it, the sibling ``tools/agent-core`` is tried, then refused.
"""
from __future__ import annotations
import importlib
import os
from pathlib import Path
import sys


def canonical_runtime(owner_root: Path) -> Path:
    owner_root = owner_root.resolve(strict=True)
    if owner_root.name == 'learning-protocol':
        repository = owner_root.parent
    elif owner_root.name == 'runtime' and owner_root.parent.name == 'study-pack' and owner_root.parent.parent.name == 'skills':
        repository = owner_root.parents[2]
    else:
        raise RuntimeError('shared_pdf_runtime_location_unavailable')
    configured = os.environ.get('LEARNING_PROTOCOL_AGENT_CORE')
    runtime = Path(configured).expanduser() if configured else repository / 'tools' / 'agent-core'
    expected = runtime / 'core' / 'document_extraction.py'
    if not expected.is_file() or expected.is_symlink():
        raise RuntimeError('shared_pdf_runtime_unavailable')
    return runtime


def extract_shared_pdf(path: Path, approved_root: Path, owner_root: Path) -> tuple[str, dict]:
    runtime = canonical_runtime(owner_root)
    inserted = str(runtime) not in sys.path
    if inserted:
        sys.path.insert(0, str(runtime))
    try:
        module = importlib.import_module('core.document_extraction')
        if Path(module.__file__).resolve() != (runtime/'core/document_extraction.py').resolve():
            raise RuntimeError('shared_pdf_runtime_identity_mismatch')
        result = module.extract(path, approved_root, mode='text', first_page=1, page_count=50)
    finally:
        if inserted:
            sys.path.remove(str(runtime))
    if not isinstance(result, dict) or result.get('status') not in {'extracted', 'partial'}:
        raise RuntimeError('shared_pdf_extraction_unavailable_or_failed')
    pages = result.get('pages')
    if not isinstance(pages, list):
        raise ValueError('invalid_shared_extraction_envelope')
    text = '\n'.join(f"\n[Page {p['page']}]\n{p['text']}" for p in pages
                     if p.get('status') == 'extracted' and isinstance(p.get('text'), str) and p['text'].strip())
    complete = result.get('coverage_complete') is True
    return text, {
        'pages': result.get('total_pages'), 'extractor': 'agent-core-bounded-pdf',
        'status': 'extracted' if complete and text else 'partial_extraction',
        'coverage_complete': complete, 'semantic_verification': False,
        'extraction_source_sha256': result.get('source_sha256'),
        'extraction_receipt': result,
    }
