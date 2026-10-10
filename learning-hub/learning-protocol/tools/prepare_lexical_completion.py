"""Explicit authoring pass over the remaining German metadata; never a build fallback.

Read already-retained primary dictionary pages and an explicitly authored usage
map. Emit proposals with field-level provenance, including genuine restrictions.
No automatic 'reviewed' flag, external calls, learner writes or silent overwrites.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.german_lexical import project
from tools.wiktionary_morphology import german_text,templates,clean,bare_title
from tools.lexical_completion import record_basis,make

ALIASES={'der Kaese':'Käse','das Glueck':'Glück','suess':'süß','muede':'müde','nervoes':'nervös','noetig':'nötig','moeglich':'möglich'}
SELECT={'der Konsum':0,'die Butter':0,'der Reis':0,'das Eis':1,'die Post':0,'die Liebe':0,'das Lob':0,'das Plastik':1,'der Tenor':1,'die Haft':0,'die Durchsetzung':0}


def field(value,kind,basis,**extra):return {'value':value,'basis_type':kind,'basis':basis,**extra}


def dictionary_fields(item,page):
    if not page or not page.get('revisions'):return {}
    revision=page['revisions'][0];raw=revision['slots']['main']['content'];body=german_text(raw)
    source='https://de.wiktionary.org/w/index.php?oldid='+str(revision['revid'])
    sha=hashlib.sha256(raw.encode()).hexdigest();pos=item['part_of_speech'];term=item['lemma']
    name='Deutsch Substantiv Übersicht' if pos=='noun' else 'Deutsch Adjektiv Übersicht'
    tables=templates(body,name)
    if len(tables)>1:
        if term not in SELECT:return {}
        tables=[tables[SELECT[term]]]
    if not tables:
        if pos=='noun' and '{{kPl.}}' in body and '{{Wortart|Substantiv|Deutsch}}' in body:
            return {k:field(v,'dictionary-transcription','Explicit kein Plural marker in the selected German entry.',source=source,source_sha256=sha)
                for k,v in {'plural':'No ordinary plural in this dictionary entry','number_scope':'Singular reference use; changed figurative or specialist senses require their own check.'}.items()}
        return {}
    if len(tables)!=1:return {}
    table=tables[0];result={}
    def get(prefix):
        return [v.strip() for k,v in table.items() if k==prefix or re.fullmatch(re.escape(prefix)+r'(?:\*|\s*\d+)',k)]
    def values(prefix,plural=False):
        raw_values=get(prefix)
        if not raw_values:return None
        if all(v in {'-','—','–'} for v in raw_values):return 'restricted'
        found=[clean(v) for v in raw_values]
        if any(v is None for v in found):return None
        return list(dict.fromkeys(found))
    if pos=='noun':
        forms=values('Nominativ Plural')
        if forms=='restricted':
            result={'plural':'No ordinary plural in this dictionary entry','number_scope':'Singular/mass/collective use as listed; this is not a ban on every figurative or technical usage.'}
        elif forms:
            result={'plural':' / '.join('die '+value for value in forms),'number_scope':'Plural forms transcribed from the selected dictionary sense.'}
            if term=='der Reis':result['number_scope']='Reise denotes varieties of rice; ordinary portions use singular Reis. Reiser belongs to the different neuter twig word.'
            if term=='das Eis':result['number_scope']='die Eis for counted portions of ice cream in this source; ice as a substance ordinarily has no plural.'
            if term=='das Lob':result['number_scope']='Lobe is uncommon for individual instances of praise; Lobs belongs to the different tennis word.'
        elif '{{kPl.}}' in body and len(tables)==1:
            result={'plural':'No ordinary plural in this dictionary entry','number_scope':'The source explicitly marks kein Plural; specialist/figurative uses remain separate.'}
    else:
        comparative=values('Komparativ');superlative=values('Superlativ')
        if comparative=='restricted' and superlative=='restricted':
            result={'comparative':'No ordinary comparative in the listed literal use',
                'superlative':'No ordinary superlative in the listed literal use',
                'comparison_scope':'Source marks no usual gradation; contextual, figurative or contrastive grading is not ruled out.'}
        elif isinstance(comparative,list) and isinstance(superlative,list):
            result={'comparative':' / '.join(comparative),
                'superlative':' / '.join(value if value.startswith('am ') else 'am '+value for value in superlative),
                'comparison_scope':'Dictionary alternatives retained; am forms are predicative/adverbial, while attributive endings depend on the noun phrase.'}
    return {key:field(value,'dictionary-transcription','Selected German morphology table; alternatives/restrictions transcribed, not inferred from absence.',source=source,source_sha256=sha) for key,value in result.items()}


def load_pages():
    pages={}
    for directory in (ROOT/'output/_completeness_work/wiktionary-cache',ROOT/'output/_release_finish/dictionary-cache'):
        for path in directory.glob('*.json'):
            data=json.loads(path.read_text())
            pages.update({p['title']:p for p in data.get('query',{}).get('pages',[])})
    return pages


def derive_verb(item,frames):
    values=project(item)['values'];word=item['lemma'];result={}
    if word in frames:
        for key,value in frames[word].items():
            result[key]=field(value,'author-construction-analysis',
                'Author analysis of the retained meaning and example, scoped to that construction; not independent review of all senses.',
                example=item.get('example',''),meaning=item.get('meaning',''))
    if 'separability' not in values:
        present=values.get('present_3sg','').strip();past=values.get('preterite_3sg','').strip()
        if word=='spazieren gehen':
            value='Two-word predicate: spazieren remains infinitive; gehen is conjugated.'
        elif word=='absehen von':value='yes: ab|sehen; von belongs to the governed phrase, not the separable prefix.'
        elif word in {'war','waren','hatte','hatten','konnte','musste','wollte','durfte','sollte','mochte','wurde'}:
            value='Not a prefixed infinitive: this is a finite form of the named base verb.'
        else:
            tokens=[token for token in re.split(r'\s+',present) if token not in {'sich','es','ich','er','sie','man'}]
            if len(tokens)==1 and re.fullmatch(r'[A-Za-zÄÖÜäöüß]+',tokens[0]):
                value='no separated particle in the supplied finite form for this sense'
            elif len(tokens)==2 and re.fullmatch(r'[A-Za-zÄÖÜäöüß]+',tokens[1]) and past.endswith(' '+tokens[1]):
                value='yes: particle '+tokens[1]+' is separated in the supplied present and past main-clause forms'
            else:value=None
        if value:result['separability']=field(value,'grammar-inference',
            'Inference from the explicitly supplied finite forms, not a guess from the spelling of an infinitive.',
            present=present,past=past,source='https://grammis.ids-mannheim.de/terms/view/1186')
    return result


INFLECTION={
 'hängen':'strong in the intransitive hanging sense; transitive hängen uses hängte/gehängt',
 'schaffen':'weak in the manage/succeed sense: schaffte, geschafft; create uses schuf, geschaffen',
 'sich verlieben':'weak','sich beeilen':'weak','sich unterhalten':'strong',
 'sich erkälten':'weak','sich erholen':'weak','spazieren gehen':'multiword predicate; gehen has irregular ging/gegangen',
 'erschrecken':'strong in the become-startled sense; transitive frighten also has weak erschreckte/erschreckt',
 'sich sehnen':'weak','raten':'strong','überlassen':'strong',
 'wiederverwenden':'weak and irregular alternatives: verwendete/verwandte wieder; wiederverwendet/wiederverwandt',
 'umwandeln':'weak','senden':'weak/irregular alternatives: sendete/sandte; gesendet/gesandt',
 'backen':'irregular: backte (older buk), gebacken; present backt/bäckt varies',
 'durchsetzen':'weak in enforcing','durchfallen':'strong','einwenden':'mixed/weak alternatives: wandte/wendete ein; eingewandt/eingewendet',
 'abwägen':'strong and weak alternatives: wog/wägte ab; abgewogen/abgewägt',
 'bedingen':'weak in causing/determining: bedingte, bedingt','untergraben':'strong',
 'übertreten':'strong in the breach-a-rule sense','absehen von':'strong base sehen in this prefixed/prepositional construction',
 'koennen':'irregular modal: kann, konnte, gekonnt; replacement infinitive in modal perfect constructions',
 'muessen':'irregular modal: muss, musste, gemusst; replacement infinitive in modal perfect constructions',
 'duerfen':'irregular modal: darf, durfte, gedurft; replacement infinitive in modal perfect constructions'}


def proposals():
    pages=load_pages();mapping=json.loads((ROOT/'knowledge/german-a1-b2/usage-frames-20260907.json').read_text())
    rows=[json.loads(line) for p in sorted((ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl')) for line in p.read_text().splitlines() if line]
    extras_path=ROOT/'knowledge/german-a1-b2/completion-exceptions-20260907.json'
    extras=json.loads(extras_path.read_text()).get('entries',{}) if extras_path.is_file() else {}
    candidates=[];remaining=[]
    for item in rows:
        old=project(item);missing=old['missing']
        if not missing:continue
        word=item['lemma'];pos=item['part_of_speech'];fields={}
        if pos in {'noun','adjective'}:
            title=ALIASES.get(word,bare_title(item))
            fields.update(dictionary_fields(item,pages.get(title)))
        elif pos=='verb':
            fields.update(derive_verb(item,mapping['frames']))
            if 'inflection_class' in missing:
                label=INFLECTION.get(word)
                if word in mapping['finite_forms']:
                    label='Inflected form of '+mapping['finite_forms'][word]+'; inherits that base’s irregular/special paradigm.'
                if label:fields['inflection_class']=field(label,'grammar-inference',
                    'Classification of the supplied principal parts in their stated sense; alternatives kept explicit.',
                    source='https://grammis.ids-mannheim.de/progr%40mm/6718')
        fields.update(extras.get(word,{}))
        selected={key:value for key,value in fields.items() if key in missing}
        if selected:
            candidates.append({'id':item['id'],'record_basis':record_basis(item),'lexical_completion':make(item,selected)})
        left=[key for key in missing if key not in selected]
        if left:remaining.append({'id':item['id'],'term':word,'pos':pos,'meaning':item['meaning'],'missing':left})
    return {'version':1,'records':candidates,'remaining':remaining,
            'entry_count':len(rows),'partial_entry_count':sum(bool(project(r)['missing']) for r in rows),
            'boundary':'Field availability is not independent review of the whole lexicon. Authored construction analyses are explicitly distinguished.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args();result=proposals()
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'proposed_entries':len(result['records']),'remaining_entries':len(result['remaining']),
                      'remaining':result['remaining']},indent=2,ensure_ascii=False))
