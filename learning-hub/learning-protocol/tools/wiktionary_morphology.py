"""Fetch primary dictionary morphology explicitly; normal builds remain offline.

Only bare lemma titles are transmitted. Source revision IDs and exact selected
form fields are retained. Ambiguous/malformed tables are withheld, never guessed.
Community dictionary extraction is not independent expert review.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import urllib.error
ROOT=Path(__file__).resolve().parents[1]
API='https://de.wiktionary.org/w/api.php'
UA='LearningProtocol/3.0 educational morphology audit (https://github.com/nibelung-vault/agents)'


def templates(text,name):
    marker='{{'+name;start=0;out=[]
    while (start:=text.find(marker,start))>=0:
        end=start;depth=0
        while end<len(text):
            if text[end:end+2]=='{{':depth+=1;end+=2
            elif text[end:end+2]=='}}':
                depth-=1;end+=2
                if depth==0:break
            else:end+=1
        if depth:break
        block=text[start:end]
        fields={}
        for key,value in re.findall(r'^\|([^=\n]+)=([^\n]*)',block,re.M):
            fields[key.strip()]=value.strip()
        out.append(fields);start=end
    return out


def clean(value):
    value=re.sub(r'<!--.*?-->','',str(value),flags=re.S).strip()
    value=re.sub(r'\[\[([^\]|]+)\|([^\]]+)\]\]',r'\2',value)
    value=re.sub(r'\[\[([^\]]+)\]\]',r'\1',value)
    value=value.replace("''",'').strip()
    if not value or len(value)>160 or any(c in value for c in '{}<>|[]'):
        return None
    if value in {'—','–','-','?','*'}:return None
    return value


def german_text(raw):
    # Do not merge another language or homographic non-German entry.
    blocks=re.split(r'(?m)(?=^==[^=].*==\s*$)',raw)
    return '\n'.join(b for b in blocks if re.search(r'^==[^\n]*\{\{Sprache\|Deutsch\}\}',b))


def morphology(raw,pos):
    text=german_text(raw)
    name={'verb':'Deutsch Verb Übersicht','noun':'Deutsch Substantiv Übersicht',
          'adjective':'Deutsch Adjektiv Übersicht'}.get(pos)
    if not name:return {},'unsupported word class'
    maps=[]
    candidates=templates(text,name)
    for table in candidates:
        result={}
        def values(prefix):
            raw_values=[value for key,value in table.items() if key==prefix or key.startswith(prefix+'*') or re.fullmatch(re.escape(prefix)+r'\s*\d+',key)]
            if any(value.strip() not in {'','-','—','–'} and clean(value) is None for value in raw_values):
                return [] # Do not hide an unresolved alternative behind one clean form.
            return sorted(set(value for raw in raw_values for value in [clean(raw)] if value))
        def one(target,prefix):
            got=values(prefix)
            if len(got)==1:result[target]=got[0]
        if pos=='verb':
            one('present_3sg','Präsens_er, sie, es')
            one('preterite_3sg','Präteritum_ich')
            one('partizip_ii','Partizip II')
            aux=values('Hilfsverb')
            if aux and all(a in {'haben','sein'} for a in aux):
                result['auxiliary']=' / '.join(aux)+(' (construction-dependent)' if len(aux)>1 else '')
        elif pos=='noun':
            genders=values('Genus');plural=values('Nominativ Plural')
            if len(genders)==1 and genders[0] in {'m','f','n'}:
                gender=genders[0]
                result['article']={'m':'der','f':'die','n':'das'}[gender]
                result['gender']={'m':'masculine (maskulin)','f':'feminine (feminin)','n':'neuter (neutrum)'}[gender]
            if plural:result['plural']=' / '.join('die '+v for v in plural)
            one('genitive_singular','Genitiv Singular')
            if plural:result['number_scope']='Dictionary table gives the listed plural form(s); sense and special uses still require review.'
        else:
            one('comparative','Komparativ');one('superlative','Superlativ')
            if 'comparative' in result and 'superlative' in result:
                result['comparison_scope']='Dictionary comparison forms; do not infer unrestricted comparison in every meaning.'
        if result:maps.append(result)
    unique={json.dumps(m,sort_keys=True,ensure_ascii=False) for m in maps}
    if len(unique)!=1 or len(maps)!=len(candidates):return {},'missing or multiple distinct sense tables; manual review required'
    return json.loads(next(iter(unique))),'primary table transcription, not independent linguistic review'


def bare_title(item):
    value=item.get('lemma',item.get('term','')).strip()
    value=re.sub(r'^(der|die|das|sich)\s+','',value)
    if not re.fullmatch(r'[A-Za-zÄÖÜäöüß-]{2,80}',value):return None
    return value


def request(titles,cache):
    key=hashlib.sha256('|'.join(titles).encode()).hexdigest()
    path=cache/(key+'.json')
    if path.is_file():return json.loads(path.read_text())
    parameters={'action':'query','prop':'revisions','titles':'|'.join(titles),
        'rvprop':'ids|timestamp|content','rvslots':'main','formatversion':'2','format':'json','maxlag':'5'}
    url=API+'?'+urllib.parse.urlencode(parameters)
    for attempt in range(4):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':UA})
            with urllib.request.urlopen(req,timeout=30) as response:
                raw=response.read(16*1024*1024+1)
                if len(raw)>16*1024*1024:raise ValueError('Dictionary response too large')
            data=json.loads(raw)
            if data.get('error'):raise RuntimeError(str(data['error']))
            path.write_text(json.dumps(data,ensure_ascii=False))
            time.sleep(1)
            return data
        except (urllib.error.URLError,TimeoutError,RuntimeError) as exc:
            if attempt==3:raise
            time.sleep(min(20,2**(attempt+1)))
    raise RuntimeError('Source request failed')


def extract_record(item,page,flexion=None):
    revisions=page.get('revisions',[])
    if not revisions:return None
    rev=revisions[0];raw=rev.get('slots',{}).get('main',{}).get('content','')
    forms,reason=morphology(raw,item['part_of_speech'])
    if not forms:return None
    sources=[{'title':page['title'],'revision':rev['revid'],
              'url':'https://de.wiktionary.org/w/index.php?oldid='+str(rev['revid']),
              'raw_sha256':hashlib.sha256(raw.encode()).hexdigest()}]
    if item['part_of_speech']=='verb' and flexion and flexion.get('revisions'):
        f=flexion['revisions'][0];body=f['slots']['main']['content']
        regular='{{Deutsch Verb regelmäßig' in body
        irregular='{{Deutsch Verb unregelmäßig' in body
        if regular!=irregular:
            forms['inflection_class']='weak / regular (dictionary classification)' if regular else 'irregular (strong/mixed distinction needs sense review)'
            sources.append({'title':flexion['title'],'revision':f['revid'],
                'url':'https://de.wiktionary.org/w/index.php?oldid='+str(f['revid']),
                'raw_sha256':hashlib.sha256(body.encode()).hexdigest()})
    return {'term':item['lemma'],'pos':item['part_of_speech'],'dictionary_forms':forms,
        'dictionary_evidence':{'sources':sources,'extracted_on':datetime.now(timezone.utc).date().isoformat(),
            'method':reason,'license':'CC BY-SA 4.0','attribution':'German Wiktionary contributors',
            'meaning':'Selected morphology fields transcribed; table membership does not prove every sense or missing property.'}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch',action='store_true',help='Authorize bare-lemma requests to the primary dictionary API')
    args=parser.parse_args()
    if not args.fetch:parser.error('Network access requires explicit --fetch')
    rows=[json.loads(line) for p in sorted((ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl')) for line in p.read_text().splitlines() if line]
    eligible=[r for r in rows if r['part_of_speech'] in {'noun','verb','adjective'} and bare_title(r)]
    titles=set(bare_title(r) for r in eligible)
    titles.update('Flexion:'+bare_title(r) for r in eligible if r['part_of_speech']=='verb')
    titles=sorted(titles);cache=ROOT/'output/_completeness_work/wiktionary-cache';cache.mkdir(parents=True,exist_ok=True)
    pages={}
    for start in range(0,len(titles),40):
        data=request(titles[start:start+40],cache)
        pages.update({p['title']:p for p in data.get('query',{}).get('pages',[])})
        print('Retrieved dictionary batch',start//40+1,'/',(len(titles)+39)//40,flush=True)
    records=[];missing=[]
    for item in eligible:
        title=bare_title(item)
        record=extract_record(item,pages.get(title,{}),pages.get('Flexion:'+title))
        if record:records.append(record)
        else:missing.append({'term':item['lemma'],'reason':'No single unambiguous supported form table'})
    report={'version':'wiktionary-morphology-v1','license':'CC BY-SA 4.0','attribution':'German Wiktionary contributors; individual immutable revision URLs recorded.',
        'boundary':'Primary dictionary form extraction, not independent review of all grammar or course content.',
        'eligible_entries':len(eligible),'entries':records,'not_resolved':missing}
    destination=ROOT/'knowledge/german-a1-b2/dictionary-morphology.json'
    destination.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'eligible':len(eligible),'extracted':len(records),'unresolved':len(missing)}))


if __name__=='__main__':main()
