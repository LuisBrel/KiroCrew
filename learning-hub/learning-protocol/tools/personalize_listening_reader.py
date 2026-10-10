"""Embed checked personal audio into an existing complete reader without rerendering.

Local personal copy only. Shared/release templates never contain system-voice
recordings or learner-recorded audio. Existing personal state is not overwritten.
"""
from __future__ import annotations
import argparse,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.guide_progress_reader import inspect_html
from tools.listening_practice import inspect_saved_audio,html_panel,load_personal_media,release_safe


def personalize(reader,audio_manifest,out):
    reader=Path(reader);out=Path(out).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'output').resolve()):
        raise ValueError('Use a new repository-local personal destination')
    source=reader.read_text();progress=inspect_html(reader)
    release_safe(source);data=inspect_saved_audio(source)
    if not data:raise ValueError('Reader has no listening inventory')
    media=load_personal_media(audio_manifest,data['studios'])
    start=source.index('<details id="listening-panel">')
    finish=re.search(r'<script id="learning-audio-data" type="application/json">.*?</script>',source,re.S)
    if not finish or finish.start()<start:raise ValueError('Audio panel boundaries are invalid')
    result=source[:start]+html_panel(data['studios'],media=media)+source[finish.end():]
    if len(result.encode())>160*1024*1024:raise ValueError('Personal reader exceeds bounded size')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:f.write(result)
    assert inspect_html(out)['state']==progress['state']
    saved=inspect_saved_audio(result)
    assert set(saved['media'])=={s['id'] for s in data['studios']}
    return {'file':str(out.relative_to(ROOT)),'bytes':out.stat().st_size,
        'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'embedded_recordings':len(saved['media']),
        'rights':'personal-only; not published','section_progress_preserved':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reader',type=Path)
    p.add_argument('--audio-manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    print(json.dumps(personalize(a.reader,a.audio_manifest,a.out),indent=2))
