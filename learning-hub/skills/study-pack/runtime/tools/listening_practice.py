"""Bounded audio tasks with explicit evidence conditions, not CEFR certification.

Original scripts may be distributed. Personal system-voice recordings and learner
recordings must never enter a public/course-template release or Git source.
"""
from __future__ import annotations
import base64
import hashlib
import html
import json
from pathlib import Path
import re

VERSION='german-listening-v1'
LEVELS=('A1','A2','B1','B2')


def validate(studios):
    errors=[];seen=set()
    if not isinstance(studios,list) or len(studios)>32:return ['Invalid listening inventory']
    for s in studios:
        if not isinstance(s,dict):errors.append('Listening entry must be an object');continue
        identifier=s.get('id','')
        if not isinstance(identifier,str) or not re.fullmatch(r'DE-LISTEN-[A-Z0-9-]{1,60}',identifier):
            errors.append('Invalid listening ID');continue
        if identifier in seen:errors.append('Duplicate listening ID')
        seen.add(identifier)
        if s.get('level') not in LEVELS:errors.append('Invalid listening level')
        if any(not isinstance(s.get(k),str) or not s[k].strip() or len(s[k])>800 for k in ('title','gist')):
            errors.append('Missing or invalid listening title/gist')
        text=s.get('transcript')
        if not isinstance(text,str) or not 10<len(text)<12000:errors.append('Invalid bounded original script');continue
        if not isinstance(s.get('questions'),list) or not 1<=len(s['questions'])<=12:errors.append('Missing questions');continue
        for q in s['questions']:
            if not isinstance(q,dict):errors.append('Question must be an object');continue
            options=q.get('options',[]);correct=q.get('correct')
            if (not isinstance(options,list) or not 2<=len(options)<=6 or type(correct) is not int or not 0<=correct<len(options)
                or not all(isinstance(x,str) and x.strip() for x in options)):
                errors.append('Invalid answer options')
            if not isinstance(q.get('evidence'),str) or not q['evidence'] or q['evidence'] not in text:errors.append('Answer evidence absent from the script')
            if any(not isinstance(q.get(k),str) or not q[k].strip() for k in ('reason','question')):errors.append('Answer needs a question and rationale')
        pronunciation=s.get('pronunciation')
        if not isinstance(pronunciation,dict) or not all(isinstance(pronunciation.get(k),str) and pronunciation[k].strip() for k in ('focus','prompt','repair')):
            errors.append('Missing speaking/repair task')
        if not isinstance(s.get('external_practice'),str) or not re.fullmatch(r'https://www\.goethe\.de/de/spr/prf/ueb/p[ab][12]\.html',s.get('external_practice','')):
            errors.append('Unexpected official-practice destination')
    return errors


def script_hash(text):return hashlib.sha256(text.encode('utf-8')).hexdigest()


def add_to_doc(doc,studios,task):
    from tools.gen_utils import add_callout,add_table_with_header,add_bookmark
    if validate(studios):raise ValueError(validate(studios))
    doc.core_properties.keywords='lp-listening-sha256:'+inventory_hash(studios)
    doc.add_heading('Listening, pronunciation and communication repair',level=1)
    add_bookmark(doc.paragraphs[-1],'listening_studios')
    add_callout(doc,'Use the audio panel in the complete HTML edition or an explicitly prepared local recording. Answer before opening the transcript. Reading the script is a different practice condition, not listening evidence.',label='Listen before reading',kind='prompt',auto_math=False)
    doc.add_paragraph('These are original fictional scripts with instructional A1–B2 placement, not official examination tasks. Synthesized speech is controlled practice, not proof of natural-speech readiness. Use the linked official material for additional speakers and assessment conditions.')
    add_table_with_header(doc,['Evidence condition','What the result can show'],[
        ['Audio only, normal speed, transcript hidden','Comprehension of this particular recording under the recorded replay conditions.'],
        ['Slower audio or transcript opened','Assisted practice; keep it separate from the first listening attempt.'],
        ['Speaking recording reviewed by a listener','A scoped observation of intelligibility, sound articulation, prosody and repair.'],
        ['Text answer or automatic transcription alone','Not an assessment of the learner’s pronunciation.']],widths_dxa=[3500,5860],auto_math=False)
    doc.add_paragraph('Pronunciation rubric: a listener records what was understood, any sound contrast that changed meaning, whether stress/pauses conveyed the message, and whether a repair helped. Use not assessed, needs support, generally intelligible, or clear in this task for each dimension. Retaining an accent is not itself an error. No rubric result is automatically converted to a CEFR level or learner mastery.')
    for s in studios:
        doc.add_heading(s['level']+' · '+s['title'],level=2)
        doc.add_paragraph('Audio ID: '+s['id']+' · '+s['gist'])
        doc.add_paragraph('First listen without the transcript, record answers, then listen again only when needed. Record replay, speed and assistance. Return later with a changed scenario and another speaker.')
        for index,q in enumerate(s['questions'],1):
            prompt=q['question']+'\n'+'\n'.join(chr(65+i)+'. '+v for i,v in enumerate(q['options']))
            answer=chr(65+q['correct'])+'. '+q['options'][q['correct']]+'\nEvidence in the original script: '+q['evidence']+'\n'+q['reason']
            task(prompt,answer,s['id']+'-Q'+str(index),kind='audio comprehension',details=q,title=s['level']+' · '+s['title'])
        doc.add_paragraph('Speaking focus: '+s['pronunciation']['focus'])
        doc.add_paragraph('Independent production: '+s['pronunciation']['prompt'])
        doc.add_paragraph('Repair and listener check: '+s['pronunciation']['repair'])
        task('Open the transcript only after your first listening answers; compare what you heard with the exact original text.',s['transcript'],s['id']+'-TRANSCRIPT',kind='assisted transcript review',details=s,title=s['level']+' · '+s['title']+' · Transcript')
        doc.add_paragraph('Official additional listening/speaking practice: '+s['external_practice'])


def html_panel(studios, *, media=None):
    errors=validate(studios)
    if errors:raise ValueError(errors)
    if not studios:return ''
    media=media or {};blocks=[]
    for s in studios:
        identifier=s['id'];questions=[]
        for index,q in enumerate(s['questions']):
            options=''.join(f'<label><input type="radio" name="{identifier}-{index}" data-answer="{identifier}:{index}" value="{i}"> {html.escape(v)}</label>' for i,v in enumerate(q['options']))
            questions.append(f'<fieldset><legend>{html.escape(q["question"])}</legend>{options}</fieldset>')
        raw=media.get(identifier,{})
        source=(' src="data:audio/mp4;base64,'+raw['base64']+'"') if raw else ''
        dimensions=''.join('<label>'+html.escape(label)+' <select data-dimension="'+identifier+':'+key+'">'+''.join('<option value="'+str(i)+'">'+html.escape(v)+'</option>' for i,v in enumerate(['Not assessed','Needs support','Generally intelligible in this task','Clear in this task']))+'</select></label>' for key,label in [('intelligibility','Overall intelligibility'),('articulation','Sound articulation'),('prosody','Stress, rhythm and phrasing'),('repair','Communication repair')])
        blocks.append(f'''<section class="listening-unit" data-listening="{identifier}">
<h3>{html.escape(s['level']+' · '+s['title'])}</h3><p>{html.escape(s['gist'])}</p>
<audio controls preload="none" data-listen="{identifier}"{source}></audio>
<button type="button" data-speak="{identifier}">Listen with a local German voice</button>
<p class="small" data-audio-source="{identifier}">{'Personal synthesized recording; not for public redistribution.' if raw else 'No recording embedded. The button uses only an available on-device German voice; it does not send text to a service.'}</p>
{''.join(questions)}<button type="button" data-score="{identifier}">Check this attempt</button>
<p role="status" data-result="{identifier}">No recorded attempt.</p>
<details data-transcript="{identifier}"><summary>Show transcript — assisted reading</summary><p>{html.escape(s['transcript'])}</p></details>
<details><summary>Pronunciation and communication repair</summary>
<p><b>Focus:</b> {html.escape(s['pronunciation']['focus'])}</p><p>{html.escape(s['pronunciation']['prompt'])}</p><p>{html.escape(s['pronunciation']['repair'])}</p>
<label>Optional local recording for a listener to assess <input type="file" accept="audio/wav,audio/mpeg,audio/mp4,.wav,.mp3,.m4a" data-recording="{identifier}"></label>
<audio controls preload="none" data-own-audio="{identifier}"></audio>
<p>Listen to the attached recording before adding a dimension rating. Ratings remain listener/self-report.</p>{dimensions}
<label>Reviewer / listening context <input maxlength="200" data-reviewer="{identifier}"></label>
<label>Observed intelligibility, sound articulation, prosody and repair <textarea maxlength="2500" data-pronunciation-notes="{identifier}"></textarea></label>
<p class="small">A recording remains in your saved personal copy only. No microphone is accessed and nothing is uploaded. These notes are listener/self-report, not an automatic pronunciation or CEFR score.</p></details></section>''')
    data={'version':VERSION,'studios':studios,'attempts':{},'media':media,
          'rights':'personal-only' if media else 'original-scripts-only',
          'recordings':{},'pronunciation':{}}
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return '''<details id="listening-panel"><summary>Audio listening and pronunciation studios</summary>
<p>Listen before opening the transcript. Record replay and assistance separately. The questions assess these original recordings, not an official CEFR level. Local synthesized speech should be supplemented with natural speakers and official practice.</p>
<p>Use Save my copy to retain answers and any locally selected recording. No section completion or mastery is inferred from a listening score.</p>'''+''.join(blocks)+f'</details><script id="learning-audio-data" type="application/json">{raw}</script>'


def inspect_saved_audio(source):
    found=re.findall(r'<script id="learning-audio-data" type="application/json">(.*?)</script>',source,re.S)
    if not found:return None
    if len(found)!=1 or len(found[0])>32*1024*1024:raise ValueError('Invalid saved audio record size')
    data=json.loads(found[0])
    if not isinstance(data,dict):raise ValueError('Saved audio record must be an object')
    if data.get('version')!=VERSION or validate(data.get('studios',[])):raise ValueError('Invalid listening content')
    known={s['id'] for s in data['studios']}
    if any(not isinstance(data.get(k),dict) or set(data[k])-known for k in ('attempts','recordings','pronunciation','media')):
        raise ValueError('Unknown listening state IDs')
    return data


def release_safe(source):
    data=inspect_saved_audio(source)
    if data and (data['rights']!='original-scripts-only' or data['attempts'] or data['recordings'] or data['pronunciation'] or data['media']):
        raise ValueError('Personal audio, learner attempts or restricted recordings must not enter a course-template release')
    return True


def inventory_hash(studios):
    return hashlib.sha256(json.dumps(studios,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def load_personal_media(manifest_path,studios):
    manifest_path=Path(manifest_path).resolve();raw=json.loads(manifest_path.read_text())
    if raw.get('version')!='personal-listening-audio-v1' or raw.get('rights')!='personal-noncommercial-no-public-redistribution':
        raise ValueError('Unexpected personal-audio manifest or usage scope')
    by={s['id']:s for s in studios};media={};total=0
    for record in raw.get('records',[]):
        identifier=record['id']
        if identifier not in by:continue
        if identifier in media:raise ValueError('Duplicated audio identity')
        relative=Path(record['file'])
        if relative.is_absolute() or len(relative.parts)!=1 or relative.suffix!='.m4a':raise ValueError('Unsafe audio asset path')
        target=manifest_path.parent/relative
        if target.is_symlink() or not target.is_file() or target.stat().st_size>2*1024*1024:raise ValueError('Invalid bounded local audio')
        data=target.read_bytes();total+=len(data)
        if total>12*1024*1024 or hashlib.sha256(data).hexdigest()!=record['sha256']:
            raise ValueError('Audio identity/size mismatch')
        if record['script_sha256']!=script_hash(by[identifier]['transcript']):raise ValueError('The recording belongs to an older script')
        media[identifier]={'base64':base64.b64encode(data).decode(),'sha256':record['sha256'],
            'script_sha256':record['script_sha256'],'duration_seconds':record['duration_seconds'],'personal_only':True}
    if set(media)!=set(by):raise ValueError('Not all declared listening clips are present')
    return media
