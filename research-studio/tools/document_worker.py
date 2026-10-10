#!/usr/bin/env python3
"""Bounded local extraction worker. No OCR, networking or external commands."""
import base64,hashlib,io,json,sys

MAX_INPUT=8_000_000
MAX_TEXT=1_000_000


def apply_resource_limits(resource_module):
    for limit,values in (
        (resource_module.RLIMIT_AS,(768*1024*1024,768*1024*1024)),
        (resource_module.RLIMIT_CPU,(20,20)),
    ):
        try:resource_module.setrlimit(limit,values)
        except (OSError,ValueError):pass


def main():
    try:
        import resource
    except ImportError:resource=None
    if resource is not None:
        # Some hosts reject lowering a hard limit beneath an inherited
        # unlimited soft limit. The parent still enforces wall-clock, input,
        # and output bounds, and a supported CPU limit remains worthwhile.
        apply_resource_limits(resource)
    obj=json.loads(sys.stdin.buffer.read(12_000_001))
    raw=base64.b64decode(obj['base64'],validate=True)
    if len(raw)>MAX_INPUT:raise ValueError('Input exceeds 8 MB')
    if obj['format']=='pdf':
        try:
            from pypdf import PdfReader
        except ImportError:
            # Distinct exit so the parent names the real cause instead of blaming the file:
            # the app's own guard can see a dependency the isolated worker cannot.
            print(json.dumps({'error':'optional dependency unavailable: pypdf'}),file=sys.stderr)
            sys.exit(3)
        from importlib.metadata import version
        reader=PdfReader(io.BytesIO(raw),strict=True)
        if reader.is_encrypted:raise ValueError('Encrypted PDFs are not accepted')
        if not 1<=len(reader.pages)<=300:raise ValueError('Page count exceeds limit')
        pages=[];count=0
        for page in reader.pages:
            t=page.extract_text() or '';count+=len(t)
            if count>MAX_TEXT:raise ValueError('Extracted text exceeds limit')
            pages.append(t)
        parser='pypdf '+version('pypdf')+'; text only'
    elif obj['format']=='text':
        pages=[raw.decode('utf-8-sig')];parser='UTF-8 text v1'
    else:raise ValueError('Unknown document format')
    if not 0<sum(map(len,pages))<=MAX_TEXT or any('\x00' in t for t in pages):raise ValueError('Empty, invalid, or oversized extracted text')
    # Write UTF-8 bytes explicitly. The parent runs this worker with -I, which ignores
    # PYTHONIOENCODING, so print() used the locale code page: on Windows (cp1252) any
    # emoji, Greek letter or maths symbol in a document raised UnicodeEncodeError.
    sys.stdout.buffer.write(json.dumps({'pages':pages,'content_sha256':hashlib.sha256(raw).hexdigest(),'parser':parser},ensure_ascii=False).encode('utf-8'))
    sys.stdout.buffer.flush()

if __name__=='__main__':
    try:main()
    except Exception as e:
        # Never echo arbitrary file content or internal filesystem paths.
        print(json.dumps({'error':'Document extraction refused: '+type(e).__name__}),file=sys.stderr)
        sys.exit(1)
