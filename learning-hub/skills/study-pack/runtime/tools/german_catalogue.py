"""One sense-aware lexical catalogue for German glossary, lessons and level banks.

Rendering is a projection, not a new factual source. Original terms, meanings,
level introductions and IDs stay intact. Inflected forms are linked only from an
explicit retained relation, never by removing a prefix/suffix or guessing grammar.
"""
from __future__ import annotations
from collections import Counter, defaultdict
import copy
import hashlib
import json
import re
import unicodedata
from tools.german_lexical import project, word_class, UNKNOWN
from docx.shared import Pt
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

LEVELS=('A1','A2','B1','B2','C1')
GROUPS=(('verb','Verbs'),('noun','Nouns'),('adjective','Adjectives'),
        ('adverb','Adverbs'),('preposition','Prepositions'),
        ('pronoun-determiner','Pronouns and determiners'),('conjunction','Conjunctions'),
        ('number','Numbers'),('finite','Finite past forms and base paradigms'),('alias','Alternative spellings — not new headwords'),('participle','Participle forms and infinitive links'),
        ('phrase','Phrases'),('idiom','Idioms'),('collocation','Collocations'),
        ('interjection','Interjections'),('question-phrase','Question phrases'),('review','Vocabulary for review'),('other','Other entries'))
GROUP_NAMES=dict(GROUPS)


def normalized(value):
    # lower(), not casefold(): German Maße and Masse must remain different words.
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',str(value))).strip().lower()


def term(item): return str(item.get('term',item.get('lemma','')))
def group(item):
    if item.get('lexical_form_type')=='finite-past':return 'finite'
    if item.get('spelling_alias_of'):return 'alias'
    if item.get('review_of'):return 'review'
    value=word_class(item.get('pos',item.get('part_of_speech')))
    return value if value in GROUP_NAMES else 'other'
def item_anchor(item):
    identity=item.get('id') or (term(item)+'|'+group(item)+'|'+str(item.get('meaning','')))
    return 'lex_'+hashlib.sha256(str(identity).encode()).hexdigest()[:28]
def group_anchor(reference_id,pos):
    return 'lexg_'+hashlib.sha256((reference_id+':'+pos).encode()).hexdigest()[:26]


def level_of(reference):
    found=re.fullmatch(r'DE-LEXICON-(A1|A2|B1|B2|C1)',str(reference.get('id','')))
    return found.group(1) if found else None


def references(package):
    return [r for r in package.get('reference_sections',[]) if level_of(r)]


class Catalogue:
    def __init__(self, package):
        self.package=package;self.rows=[];self.by_term=defaultdict(list);self.by_id={}
        self.errors=[];seen={}
        self.levels=[level_of(r) for r in references(package)]
        if len(set(self.levels))!=len(self.levels):self.errors.append('Repeated level-reference bank')
        for reference in references(package):
            level=level_of(reference)
            for original in reference.get('lexicon',[]):
                if not isinstance(original,dict):self.errors.append('Unnamed lexical row');continue
                item=copy.deepcopy(original);item.setdefault('level',level)
                identifier=item.get('id');key=(normalized(term(item)),group(item),normalized(item.get('meaning','')))
                if not identifier:self.errors.append('Canonical lexical entry needs stable ID: '+term(item))
                elif identifier in self.by_id:self.errors.append('Duplicate lexical ID: '+identifier)
                if item['level']!=level:self.errors.append('Entry level differs from containing bank: '+term(item))
                if key in seen:self.errors.append('Duplicate introduction: '+term(item)+' in '+seen[key]+' and '+level)
                seen[key]=level;self.rows.append(item);self.by_term[normalized(term(item))].append(item)
                if identifier:self.by_id[identifier]=item
        self.support_by_id={}
        for item in package.get('lexical_prerequisites',[]):
            identifier=item.get('id')
            if not identifier or identifier in self.by_id or identifier in self.support_by_id:
                self.errors.append('Duplicate or missing prerequisite lexical ID');continue
            self.support_by_id[identifier]=item
            self.by_term[normalized(term(item))].append(item)
        self.all_by_id={**self.by_id,**self.support_by_id}
        for item in self.rows + list(self.support_by_id.values()):
            if item.get('base_lexical_id'):
                base=self.all_by_id.get(item['base_lexical_id'])
                if not base or group(base) not in {'verb','alias'} or group(item)!='participle':
                    self.errors.append('Invalid explicit participle/base link: '+term(item))
            for error in project(item)['errors']:self.errors.append(term(item)+': '+error)
            if item.get('spelling_alias_of'):
                target=self.all_by_id.get(item['spelling_alias_of'])
                if not target or target['id']==item['id'] or word_class(target.get('pos'))!='verb':
                    self.errors.append('Invalid spelling-alias target: '+term(item))
            if item.get('lexical_form_type')=='finite-past' and not item.get('base_infinitive'):
                self.errors.append('Finite form needs its named base verb')
            if item.get('review_of'):
                target=self.all_by_id.get(item['review_of'])
                if (not target or target['id']==item['id'] or target.get('level') not in LEVELS
                    or item['level'] not in LEVELS or LEVELS.index(target['level'])>LEVELS.index(item['level'])):
                    self.errors.append('Review must point to an entry at the same or an earlier level: '+term(item))
                elif word_class(target.get('pos'))!=word_class(item.get('pos')):
                    self.errors.append('Review changes the word class: '+term(item))
                elif target['level']==item['level'] and (
                    target.get('review_of') or normalized(term(target))!=normalized(term(item))
                    or normalized(target.get('meaning',''))!=normalized(item.get('meaning',''))
                ):
                    self.errors.append('Review at the same level must refer to the original headword and sense: '+term(item))
        expected=package.get('meta',{}).get('lexical_levels',self.levels)
        if any(level not in LEVELS for level in expected) or list(expected)!=[level for level in LEVELS if level in expected]:
            self.errors.append('Expected lexical levels must be unique and ordered from A1 through C1')
        if set(expected)!=set(self.levels):self.errors.append('Declared levels do not match the available lexical banks')
        inventory=package.get('lexical_inventory')
        if package.get('meta',{}).get('lexical_layout')=='level-wordclass-v2' and not inventory:
            self.errors.append('Required canonical lexical inventory is missing')
        if inventory is not None:
            if set(inventory)!=set(self.levels):self.errors.append('Inventory levels differ from rendered levels')
            for level,expected_ids in inventory.items():
                actual=[r['id'] for r in self.rows if r['level']==level]
                if len(expected_ids)!=len(set(expected_ids)) or set(actual)!=set(expected_ids):
                    self.errors.append('Canonical inventory differs from level '+level)


    def lookup(self, value, pos=None):
        matches=self.by_term.get(normalized(value),[])
        if pos:matches=[r for r in matches if group(r)==pos]
        if len({normalized(r.get('meaning','')) for r in matches})==1:
            matches=[r for r in matches if not r.get('review_of')] or matches
        return matches[0] if len(matches)==1 else None

    def resolve(self,item):
        if item.get('id') in self.all_by_id:return self.all_by_id[item['id']]
        matches=self.by_term.get(normalized(term(item)),[])
        if item.get('pos') or item.get('part_of_speech'):
            matches=[r for r in matches if group(r)==group(item)]
        if len(matches)==1:return matches[0]
        meaning=normalized(item.get('meaning',item.get('definition','')))
        exact=[r for r in matches if normalized(r.get('meaning',''))==meaning]
        exact=[r for r in exact if not r.get('review_of')] or exact
        return exact[0] if len(exact)==1 else None

    def base_verb(self,item):
        if group(item)!='participle':return None
        if item.get('base_lexical_id'):
            base=self.all_by_id.get(item['base_lexical_id'])
            return base if base and group(base) in {'verb','alias'} else None
        text=' '.join(str(item.get(k,'')) for k in ('meaning','notes','definition'))
        found=re.search(r'(?:past )?participle of\s+([^()]+?)(?:\)|$)',text,re.I)
        if not found:return None
        return self.lookup(found.group(1).strip().rstrip('.'),pos='verb')

    def report(self):
        levels={};unlinked=[];missing=[]
        for level in self.levels:
            rows=[r for r in self.rows if r['level']==level]
            reviews=[r for r in rows if group(r)=='review']
            same_level=sum(self.all_by_id.get(r['review_of'],{}).get('level')==level for r in reviews)
            levels[level]={'entries':len(rows),'by_word_class':dict(Counter(group(r) for r in rows)),
                'headword_entries':sum(group(r) not in {'participle','finite','alias','review'} for r in rows),
                'earlier_level_review_entries':len(reviews)-same_level,'same_level_review_entries':same_level,
                'participle_form_entries':sum(group(r)=='participle' for r in rows),
                'finite_form_entries':sum(group(r)=='finite' for r in rows),
                'spelling_alias_entries':sum(group(r)=='alias' for r in rows)}
        for row in self.rows:
            details=project(row)
            if details['missing']:missing.append({'id':row['id'],'term':term(row),'level':row['level'],
                'word_class':group(row),'fields':details['missing']})
            if group(row)=='participle' and self.base_verb(row) is None:
                unlinked.append({'id':row['id'],'term':term(row),'reason':'No unique explicitly named infinitive in this guide'})
        glossary=[]
        for index,row in enumerate(self.package.get('glossary',[])):
            if isinstance(row,dict) and self.resolve(row) is None:
                glossary.append({'index':index,'term':row.get('term',''),'status':'definition retained; lexical link unresolved'})
        return {'version':'german-level-catalogue-v1','valid':not self.errors,'errors':self.errors,
            'levels':levels,'entry_count':len(self.rows),'headword_entries':sum(group(r) not in {'participle','finite','alias','review'} for r in self.rows),
            'missing_metadata_entries':len(missing),'missing_by_field':dict(Counter(k for r in missing for k in r['fields'])),
            'missing_metadata':missing,'unlinked_participles':unlinked,'unlinked_glossary':glossary,
            'all_declared_entries_renderable':not self.errors,
            'universal_cefr_vocabulary_complete':False,
            'scope':'Counts cover the authored inventory. CEFR is not a universal finite German word list; formal source-list comparison remains a separate reviewed coverage task.'}


def _source_note(item):
    if item.get('lexical_completion'):
        kinds={r['basis_type'] for r in item['lexical_completion']['fields'].values()}
        suffix='construction analysis / grammar inference' if kinds-{'dictionary-transcription'} else 'dictionary form transcription'
        return 'Metadata: '+suffix+'. Independent whole-entry review not implied.'
    if item.get('lexical_review'):
        return 'Selected sense review; source details are retained.'
    sources=item.get('dictionary_evidence',{}).get('sources',[])
    if sources:return 'Dictionary transcription · rev. '+', '.join(str(x['revision']) for x in sources)
    return 'Retained authored entry; not independently reviewed.'


def _usage(item,values):
    chunks=[]
    for label,key in [('Construction / case','government'),('Sense','sense_note')]:
        if values.get(key):chunks.append('**'+label+':** '+values[key])
    if item.get('example'):chunks.append('**Example:** '+str(item['example']))
    if item.get('example_translation'):chunks.append('**Meaning:** '+str(item['example_translation']))
    if item.get('notes') and not values.get('sense_note'):chunks.append('**Use:** '+str(item['notes']))
    chunks.append(_source_note(item))
    return '\n'.join(chunks)


def table_spec(pos):
    if pos=='noun':return ['Noun / meaning','Article / gender','Plural','Use / example'],[2250,1560,1690,3860]
    if pos=='alias':return ['Spelling / meaning','Präsens / Präteritum','Partizip II / auxiliary','Type / properties','Construction / example'],[1700,1500,1820,2130,2210]
    if pos=='finite':return ['Displayed past form','Base infinitive','Partizip II / auxiliary','Base type / properties','Construction / example'],[1700,1500,1820,2130,2210]
    if pos=='verb':return ['Infinitive / meaning','Präsens / Präteritum','Partizip II / auxiliary','Type / properties','Construction / example'],[1700,1500,1820,2130,2210]
    if pos=='participle':return ['Displayed form / meaning','Base infinitive','Partizip II / auxiliary','Type / properties','Use / example'],[1800,1300,1800,2130,2330]
    if pos=='adjective':return ['Adjective / meaning','Komparativ','Superlativ','Use / example'],[2250,1680,1680,3750]
    return ['Expression / meaning','Word class / forms','Use / example'],[2800,2760,3800]


def row_values(item,catalogue=None):
    pos=group(item);base=catalogue.base_verb(item) if pos=='participle' and catalogue else None
    canonical=None
    if catalogue:
        canonical=catalogue.all_by_id.get(item.get('id',''))
        if canonical is None:
            candidate=catalogue.lookup(term(item),pos=pos)
            if candidate and normalized(candidate.get('meaning',''))==normalized(item.get('meaning','')):canonical=candidate
    selected=base or canonical or item;projection=project(selected)
    if projection['errors']:raise ValueError('; '.join(projection['errors']))
    values=projection['values']
    def value(key):return values.get(key,UNKNOWN)
    def labelled(label,key):return '**'+label+':** '+value(key)
    spelling=item.get('display_spelling') or project(item)['values'].get('standard_spelling') or term(item)
    identity='**'+spelling+'**\n'+str(item.get('_display_meaning',item.get('meaning','')))
    if spelling!=term(item):identity+='\nRetained source spelling: '+term(item)
    if item.get('review_of'):identity+='\nReview of an existing headword.'
    if item.get('level'):identity+='\nIntroduced: '+str(item['level'])
    usage=_usage(item,values)
    if pos=='noun':
        cells=[identity,value('article')+'\n'+value('gender'),value('plural'),
               labelled('Number / sense','number_scope')+'\n'+usage]
    elif pos in {'verb','participle','finite','alias'}:
        forms=labelled('Partizip II','partizip_ii')+'\n'+labelled('Auxiliary','auxiliary')
        properties='\n'.join(labelled(label,key) for label,key in [('Inflection','inflection_class'),
             ('Verb role','verb_role'),('Separable','separability'),('Reflexive','reflexivity')])
        principal=labelled('Präsens','present_3sg')+'\n'+labelled('Präteritum','preterite_3sg')
        if pos=='finite':principal='**'+item['base_infinitive']+'**\nThe first column is a finite past form, not an infinitive.'
        if pos=='alias':identity+='\nSpelling alias: not counted as a new headword.'
        if pos=='participle':
            principal=('**'+term(base)+'**\nFirst introduced: '+base.get('level','not recorded')) if base else 'Infinitive link unresolved — inspect the source construction.'
            if base:usage+='\nForms: '+_source_note(base)
        if not values.get('government'):usage='**Construction / case:** '+UNKNOWN+'\n'+usage
        cells=[identity,principal,forms,properties,usage]
    elif pos=='adjective':
        cells=[identity,value('comparative'),value('superlative'),labelled('Comparison scope','comparison_scope')+'\n'+usage]
    elif pos=='review' and word_class(item.get('pos',item.get('part_of_speech')))=='adjective':
        forms=labelled('Komparativ','comparative')+'\n'+labelled('Superlativ','superlative')
        cells=[identity,forms,labelled('Comparison scope','comparison_scope')+'\n'+usage]
    else:
        forms=values.get('retained_forms_note','No fixed noun gender or verb paradigm applies to this word class.')
        if pos=='preposition':forms=labelled('Governed case / construction','government')
        cells=[identity,str(item.get('pos',item.get('part_of_speech',pos)))+'\n'+forms,usage]
    note=values.get('retained_forms_note')
    if note and pos in {'noun','verb','participle','adjective'}:cells[-1]+='\n**Other supplied forms:** '+note
    return cells,base


def render_grouped(doc,items,*,catalogue=None,title=None,reference_id=None,canonical=False):
    from tools.gen_utils import add_table_with_header, add_bookmark
    from tools.unified_study_guide import link
    if title:doc.add_heading(title,level=3)
    buckets=defaultdict(list)
    for item in items:
        if not isinstance(item,dict):raise ValueError('Named lexical fields are required')
        buckets[group(item)].append(item)
    for pos,label in GROUPS:
        records=buckets.get(pos,[])
        if not records:continue
        records=sorted(records,key=lambda item:(normalized(term(item)),normalized(item.get('meaning',''))))
        p=doc.add_heading(label,level=2 if reference_id else 4)
        if reference_id:add_bookmark(p,group_anchor(reference_id,pos))
        if pos=='participle':
            note=doc.add_paragraph('These are inflected-form learning records, not additional new infinitive verbs. The named base verb supplies its forms; an unresolved link is not guessed.')
            note.paragraph_format.keep_with_next=True
        headers,widths=table_spec(pos);data=[row_values(item,catalogue) for item in records]
        table=add_table_with_header(doc,headers,[row[0] for row in data],widths_dxa=widths,auto_math=False)
        for row,item,(_,base) in zip(table.rows[1:],records,data):
            p=row.cells[0].paragraphs[0]
            if canonical:add_bookmark(p,item_anchor(item))
            target=base or (catalogue.all_by_id.get(item.get('review_of') or item.get('spelling_alias_of')) if catalogue and (item.get('review_of') or item.get('spelling_alias_of')) else ((catalogue.all_by_id.get(item.get('id')) or catalogue.lookup(term(item))) if catalogue else None))
            if target and target.get('id') in (catalogue.all_by_id if catalogue else {}):
                if not canonical or target.get('id')!=item.get('id'):
                    nav=row.cells[1 if base else 0].add_paragraph()
                    link(nav,'Full entry: '+str(target.get('display_spelling') or project(target)['values'].get('standard_spelling') or term(target)),item_anchor(target))
        for row_index,row in enumerate(table.rows):
            for cell in row.cells:
                if row_index:cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_after=Pt(3)


def glossary_unit_groups(package):
    """Use authored unit IDs or an unambiguous retained term-and-meaning binding.

    Older merged glossaries store a CEFR level in ``unit``. A level is not a unit;
    recover only exact, unique section membership and retain all ambiguous rows.
    """
    from tools.build_docs import _term_and_definition
    units=package.get('units',[])
    buckets={str(unit['number']):[] for unit in units}
    membership=defaultdict(set)
    for unit in units:
        for section in unit.get('sections',[]):
            for field in ('vocabulary','vocabulary_core','definitions'):
                for entry in section.get(field,[]):
                    term_text,meaning=_term_and_definition(entry)
                    if isinstance(entry,dict) and 'definition' not in entry:
                        meaning=str(entry.get('meaning',''))
                    membership[(normalized(term_text),normalized(meaning))].add(str(unit['number']))
    shared=[]
    for row in package.get('glossary',[]):
        declared=str(row.get('unit','')) if isinstance(row,dict) else ''
        destination=declared if declared in buckets else None
        # A stale explicit unit remains unresolved; never silently reassign it.
        if not declared or declared in LEVELS:
            term_text,meaning=_term_and_definition(row)
            candidates=membership[(normalized(term_text),normalized(meaning))]
            if len(candidates)==1:destination=next(iter(candidates))
        (buckets[destination] if destination in buckets else shared).append(row)
    result=[(f"Unit {unit['number']} · {unit['title']}",buckets[str(unit['number'])])
            for unit in units if buckets[str(unit['number'])]]
    if shared:result.append(('Shared terms and terms without a unit link',shared))
    return result


def render_glossary(doc,package,catalogue):
    """Keep source meanings, unit membership, lexical forms and canonical links."""
    from tools.gen_utils import add_table_with_header
    from tools.build_docs import _term_and_definition
    doc.add_paragraph('This front lookup groups terms by their stated unit or an exact term-and-meaning match in one retained lesson. Ambiguous or unassigned terms remain in a shared lookup. Within each group, first-introduction level and word class organise the full word forms. The complete reference later in this guide retains all declared entries and linked base infinitives.')
    for unit_title,rows in glossary_unit_groups(package):
        doc.add_heading(unit_title,level=2)
        buckets=defaultdict(list);unresolved=[]
        for row in rows:
            found=catalogue.resolve(row) if isinstance(row,dict) else None
            if found:
                display=copy.deepcopy(found);display['_display_meaning']=row.get('definition','')
                buckets[found['level']].append(display)
            else:unresolved.append(list(_term_and_definition(row)))
        for level in LEVELS:
            if buckets[level]:
                doc.add_heading(level+' · glossary and word forms',level=3)
                render_grouped(doc,buckets[level],catalogue=catalogue)
        if unresolved:
            doc.add_heading('Concept definitions and unresolved lexical links',level=3)
            doc.add_paragraph('These source definitions are retained. They are not complete word records; unresolved lexical links remain in the audit.')
            add_table_with_header(doc,['Original term','Original meaning / definition'],unresolved,widths_dxa=[2900,6460],auto_math=False)


def add_roadmap(doc,catalogue):
    from tools.gen_utils import add_table_with_header, add_callout
    report=catalogue.report();rows=[]
    for level in catalogue.levels:
        counts=report['levels'][level];parts=counts['by_word_class']
        rows.append([level,str(counts['headword_entries']),str(parts.get('verb',0)),str(parts.get('noun',0)),str(counts['entries']-counts['headword_entries'])])
    doc.add_heading('Progressive vocabulary: one first-introduction record',level=2)
    add_table_with_header(doc,['Level','Headword / phrase records','Verb infinitives','Nouns','Inflected forms / review aliases'],rows,widths_dxa=[800,2490,1810,1390,2870],auto_math=False)
    add_callout(doc,'Later levels add new records and reuse earlier language in more demanding tasks. Participle and finite-form records and explicit spelling aliases are counted separately from headwords.',label='How the levels connect',kind='info',auto_math=False)
    doc.add_paragraph('Within each level use verbs, nouns, adjectives and the other word-class sections. Learn meaning and the relevant forms together; produce a changed sentence, revisit it later and distinguish recognition from independent use.')
    doc.add_paragraph('These records are selected for the curriculum. Source-list coverage, grammar, reading, listening, speaking and writing each need evidence. CEFR performance is assessed separately from vocabulary counts.')
    if report['missing_metadata_entries']:
        doc.add_paragraph(str(report['missing_metadata_entries'])+' canonical entries still lack at least one required property. Missing cells are explicit review tasks; they must not be interpreted as "no", "regular" or "not applicable".')
    return report
