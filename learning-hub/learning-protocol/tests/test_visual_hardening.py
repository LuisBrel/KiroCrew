"""Actual visual renderers; no network, untrusted source execution or learner state."""
from __future__ import annotations
import ast
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import pytest
matplotlib = pytest.importorskip("matplotlib", reason="these tests draw with matplotlib (learning-hub/requirements.txt)")
import matplotlib.pyplot as plt
from docx import Document
from docx.oxml.ns import qn
from PIL import Image, ImageDraw
from tools.visual_assets import KINDS, Canvas, derive_section_visual, hierarchy_visual, render_visual, visual_issues
from tools.visual_document import add_visual_panels, asset_record_errors, visual_parts
from tools.visual_layout import node_panels
from tools import visual_image_assets
ROOT=Path(__file__).resolve().parents[1]


def base(kind='flow', **kwargs):
    return {'id':'TEST-'+kind,'kind':kind,'title':'A readable teaching visual',
      'purpose':'Regression fixture using explicitly synthetic content.',
      'caption':'Synthetic fixture; not measured performance or a source reproduction.',
      'alt_text':'Read the labelled elements and their stated relationship.',**kwargs}


def specimen(kind,directory):
    if kind in {'flow','sequence','concept_map','mind_map','contrast'}:
        return base(kind,nodes=[{'label':'Observe','detail':'Record the actual input.'},{'label':'Compare','detail':'Keep conditions visible.'}])
    if kind=='matrix':return base(kind,panels=[{'label':'Exact values','values':[[1,2.34567890123],[0,-4.5]]}])
    if kind=='plot':return base(kind,x_label='Time (s)',y_label='Position (m)',series=[{'label':'Synthetic trajectory','x':[0,1,2],'y':[1,2,3]},{'label':'Reference trajectory','x':[0,1,2],'y':[3,1,2]}])
    if kind=='sentence_lanes':return base(kind,columns=['Subject','Verb','Remainder'],rows=[['Ich','lese','ein Buch.'],['Wir','lesen','zusammen.']])
    if kind=='reference_graph':return base(kind,names=[{'id':'a','label':'first_name'},{'id':'b','label':'second_name'}],objects=[{'id':'o','label':'One shared list'}],links=[{'from':'a','to':'o'},{'from':'b','to':'o'}])
    if kind=='timeline':return base(kind,events=[{'label':'Start','detail':'Observe the input.'},{'label':'Then','detail':'Check the result.'}])
    if kind=='image_asset':
        directory.mkdir(parents=True,exist_ok=True);path=directory/'approved.png'
        image=Image.new('RGBA',(360,240),(0,0,0,0));draw=ImageDraw.Draw(image)
        draw.rectangle((50,40,240,190),fill='#C8613A');image.save(path)
        return base(kind,src=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),license='Original test fixture',attribution='Learning Protocol tests',markers=[{'label':'Synthetic shape','box':[.13,.15,.69,.83]}])
    return base(kind)


def svg_text(path):
    return ' '.join(''.join(n.itertext()) for n in ET.parse(path).getroot().iter() if n.tag.endswith('}text'))


@pytest.mark.parametrize('kind',sorted(KINDS))
def test_every_visual_kind_renders_hashes_svg_and_docx(tmp_path,kind):
    spec=specimen(kind,tmp_path/'source');before=copy.deepcopy(spec)
    assert visual_issues(spec)==[]
    record=render_visual(spec,tmp_path/'render',base_dirs=[tmp_path/'source'])
    assert spec==before and asset_record_errors(record,tmp_path/'render')==[]
    document=Document();sizes=add_visual_panels(document,record,spec)
    assert len(document.inline_shapes)==len(record['parts'])==len(sizes)
    for image in document.inline_shapes:
        assert image._inline.docPr.get('descr')
        assert image.width.inches<=6.25+1e-6 and image.height.inches<=5.8+1e-6
    for part in record['parts']:
        assert part['width_px']>0 and part['height_px']>0
        assert ET.parse(tmp_path/'render'/part['svg']).getroot().tag=='{http://www.w3.org/2000/svg}svg'
    document.save(tmp_path/'visual.docx')


INVALID=[None,[],'text',1,True,{}, {'kind':[]},{'kind':{}},
 base('flow',nodes=None),base('flow',nodes='abc'),base('flow',nodes=[None]),
 base('flow',nodes=[{'label':None}]),base('flow',nodes=[{'label':'x','detail':[]}]),
 base('matrix',panels=None),base('matrix',panels=[None]),base('matrix',panels=[{'values':None}]),
 base('matrix',panels=[{'values':[None]}]),base('matrix',panels=[{'values':[[1],[1,2]]}]),
 base('matrix',panels=[{'values':[[True,False]]}]),base('matrix',panels=[{'values':[[float('nan')]]}]),
 base('matrix',panels=[{'values':[[10**500]]}]),base('plot',series=[None]),
 base('plot',x_label='x',y_label='y',series=[{'x':None,'y':[]}]),
 base('plot',x_label='x',y_label='y',series=[{'x':[1],'y':[True]}]),
 base('plot',x_label='x',y_label='y',series=[{'x':[1],'y':[float('inf')]}]),
 base('plot',x_label='x',y_label='y',series=[{'x':[10**500],'y':[1]}]),
 base('sentence_lanes',columns=None,rows=[]),base('sentence_lanes',columns=['a','b'],rows=[None]),
 base('sentence_lanes',columns=['a','b'],rows=[['a']]),
 base('reference_graph',names=[None],objects=[],links=[]),
 base('reference_graph',names=[{'id':[],'label':'a'}],objects=[{'id':'o','label':'o'}],links=[]),
 base('reference_graph',names=[{'id':'a','label':'a'}],objects=[{'id':'o','label':'o'}],links=[None]),
 base('timeline',events=None),base('timeline',events=[None,None]),base('image_asset',markers=[None])]


@pytest.mark.parametrize('spec',INVALID,ids=[f'malformed-{i}' for i in range(len(INVALID))])
def test_malformed_specs_report_errors_not_tracebacks(spec,tmp_path):
    assert visual_issues(spec)
    with pytest.raises(ValueError):render_visual(spec,tmp_path/'output')
    assert not (tmp_path/'output').exists()


@pytest.mark.parametrize('kind',['sentence_lanes','reference_graph','timeline','contrast'])
def test_long_valid_labels_are_measured_and_paginated(tmp_path,kind):
    long='Retain every condition and explain the observed relationship before choosing an action. '
    if kind=='sentence_lanes':spec=base(kind,columns=['Position 1','Position 2'],rows=[[long+'Preserve the end.',long+'No truncation.']]*5)
    elif kind=='reference_graph':spec=base(kind,names=[{'id':f'n{i}','label':long+'Name '+str(i)} for i in range(5)],objects=[{'id':f'o{i}','label':long+'Object '+str(i)} for i in range(4)],links=[{'from':f'n{i%5}','to':f'o{i%4}'} for i in range(10)])
    elif kind=='timeline':spec=base(kind,events=[{'label':f'Event {i}','detail':long+'Tail '+str(i)} for i in range(6)])
    else:spec=base(kind,nodes=[{'label':f'Alternative {i}','detail':long+'Tail '+str(i)} for i in range(10)])
    assert visual_issues(spec)==[]
    record=render_visual(spec,tmp_path);add_visual_panels(Document(),record,spec)
    text=' '.join(svg_text(tmp_path/p['svg']) for p in record['parts'])
    assert '…' not in text
    for p in record['parts']:
        assert p['minimum_font_px']*min(6.25,5.8*p['width_px']/p['height_px'])/p['width_px']*72>=9-1e-6


def test_full_procedure_and_continued_detail_preserve_every_token(tmp_path):
    source={'number':'1.2','title':'A complete method','procedure':[{'action':f'Action {i}: retain prerequisite.','write':f'Exact work {i}; final condition {i}.'} for i in range(11)]}
    spec=derive_section_visual(source)
    assert len(spec['nodes'])==11 and 'final condition 10.' in spec['alt_text'] and '…' not in spec['alt_text']
    detail=' '.join(f'token_{i}' for i in range(800));spec=base('flow',nodes=[{'label':'Long explanation','detail':detail}])
    panels=node_panels(spec,tmp_path/'continued');assert len(panels)>1
    assert ' '.join(item['detail'] for p in panels for item in p['source_items'])==detail
    assert all('continued' in item['label'] for p in panels[1:] for item in p['source_items'])


def test_comparison_retains_every_row_header_and_condition():
    section={'title':'Comparison','comparisons':[{'headers':['Method','Condition','Cost','Limit','Tail'],'rows':[[f'Method {i}',f'Only if condition {i}',str(i),'Do not assume equivalence',f'Last {i}'] for i in range(9)]}]}
    before=copy.deepcopy(section);spec=derive_section_visual(section);assert len(spec['nodes'])==9 and section==before
    for i,node in enumerate(spec['nodes']):
        assert node['label']==f'Method: Method {i}' and f'Condition: Only if condition {i}' in node['detail'] and f'Tail: Last {i}' in node['detail']


def test_tuple_definitions_and_complete_hierarchy_survive():
    assert [n['label'] for n in derive_section_visual({'title':'Terms','definitions':[['Alpha','First meaning'],['Beta','Second meaning']]})['nodes']]==['Alpha','Beta']
    unit={'number':'0','title':'Foundation','sections':[{'number':str(i),'title':'Section '+str(i)} for i in range(16)]}
    assert len(hierarchy_visual(unit)['nodes'])==16


def test_matrix_exact_digits_survive(tmp_path):
    spec=base('matrix',panels=[{'values':[[1.23456789012345,-0.0],[10000000001,9.87654321098765]]}])
    record=render_visual(spec,tmp_path);text=' '.join(svg_text(tmp_path/p['svg']) for p in record['parts'])
    for row in spec['panels'][0]['values']:
        for value in row:assert str(value) in text


def test_large_matrix_tiled_not_squeezed(tmp_path):
    values=[[r*9+c+0.123456789012345 for c in range(9)] for r in range(9)]
    spec=base('matrix',panels=[{'label':'Every value and coordinate','values':values}]);record=render_visual(spec,tmp_path)
    assert len(record['parts'])>1;add_visual_panels(Document(),record,spec)
    text=' '.join(svg_text(tmp_path/p['svg']) for p in record['parts'])
    for row in values:
        for value in row:assert str(value) in text


def test_repeatable_assets_restore_matplotlib_settings(tmp_path):
    spec=specimen('plot',tmp_path)
    with matplotlib.rc_context({'svg.hashsalt':'sentinel','font.family':['serif']}):
        before=matplotlib.rcParams.copy();first=render_visual(spec,tmp_path/'one');second=render_visual(spec,tmp_path/'two')
        for f in ('png_sha256','svg_sha256','spec_sha256','spec_file_sha256','renderer_sha256'):assert first[f]==second[f]
        assert matplotlib.rcParams['svg.hashsalt']==before['svg.hashsalt'] and matplotlib.rcParams['font.family']==before['font.family']
    assert not plt.get_fignums()


def test_renderer_identity_retains_previous_assets(tmp_path,monkeypatch):
    from tools import reproducible_build
    spec=specimen('flow',tmp_path);first=render_visual(spec,tmp_path);original=reproducible_build.digest
    monkeypatch.setattr(reproducible_build,'digest',lambda p:'f'*64 if Path(p).name=='visual_layout.py' else original(p))
    second=render_visual(spec,tmp_path)
    assert first['png']!=second['png'] and (tmp_path/first['png']).is_file() and (tmp_path/second['png']).is_file()


def test_failed_plot_save_closes_figure_and_cleans_staging(tmp_path,monkeypatch):
    from matplotlib.figure import Figure
    monkeypatch.setattr(Figure,'savefig',lambda *a,**kw:(_ for _ in ()).throw(OSError('simulated disk failure')))
    with pytest.raises(OSError):render_visual(specimen('plot',tmp_path),tmp_path/'out')
    assert not plt.get_fignums() and not list((tmp_path/'out').iterdir())


@pytest.mark.parametrize('field',['png','svg','specification'])
def test_manifest_detects_corrupt_assets_before_docx_mutation(tmp_path,field):
    record=render_visual(specimen('flow',tmp_path),tmp_path);path=tmp_path/record[field];path.write_bytes(path.read_bytes()+b' changed')
    assert asset_record_errors(record,tmp_path)
    doc=Document();before=doc._element.xml
    with pytest.raises(ValueError):add_visual_panels(doc,record,specimen('flow',tmp_path))
    assert doc._element.xml==before


def test_later_panel_is_not_ignored_by_audit(tmp_path):
    spec=base('flow',nodes=[{'label':str(i),'detail':'Preserve evidence before deciding.'} for i in range(15)])
    record=render_visual(spec,tmp_path);assert len(record['parts'])>1
    (tmp_path/record['parts'][-1]['svg']).write_text('broken')
    assert any('part '+str(len(record['parts'])) in s for s in asset_record_errors(record,tmp_path))


@pytest.mark.parametrize('name',['../outside.png','/tmp/outside.png','C:\\image.png','nested/file.png','name\x00.png'])
def test_manifest_paths_cannot_escape(tmp_path,name):
    assert asset_record_errors({'id':'bad','png':name,'png_sha256':'a'*64,'svg':'safe.svg'},tmp_path)


def test_actual_visual_callback_embeds_all_panels_and_one_assessment(tmp_path):
    spec=base('flow',nodes=[{'label':f'Step {i}','detail':'Preserve its condition and result.'} for i in range(14)])
    # Extract the actual nested hook. Other course systems are not faked or claimed tested.
    tree=ast.parse((ROOT/'tools/unified_study_guide.py').read_text());outer=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='build_unified_guide')
    node=next(n for n in outer.body if isinstance(n,ast.FunctionDef) and n.name=='visual')
    from types import SimpleNamespace
    doc=Document();calls=[];prose=[]
    namespace={'doc':doc,'out':tmp_path,'ctx':SimpleNamespace(base_dirs=[]),'render_visual':render_visual,'rendered_visual_ids':set(),'visual_signatures':{},'visual_manifest':[],'prose':prose.append,'task':lambda *a,**kw:calls.append((a,kw)),'json':json}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual visual callback>','exec'),namespace)
    spec.update(question='What happens?',answer='Follow the stated sequence.')
    namespace['visual'](spec);namespace['visual'](copy.deepcopy(spec))
    assert len(calls)==1 and len(prose)==1 and len(doc.inline_shapes)>1
    for i,p in enumerate(doc.paragraphs):
        if p._p.findall('.//'+qn('w:drawing')):assert p.paragraph_format.keep_with_next and doc.paragraphs[i+1].style.name=='Caption'
    with pytest.raises(ValueError,match='Conflicting'):namespace['visual'](spec|{'caption':'Different content, same ID'})


def test_transparency_composited_on_white(tmp_path):
    spec=specimen('image_asset',tmp_path/'src');spec['markers']=[]
    record=render_visual(spec,tmp_path/'out',base_dirs=[tmp_path/'src'])
    with Image.open(tmp_path/'out'/record['png']) as image:
        assert image.getpixel((0,0))==(255,255,255) and image.getpixel((100,100))==(200,97,58) and 'exif' not in image.info


def test_approved_snapshot_used_instead_of_reopening_changed_file(tmp_path,monkeypatch):
    spec=specimen('image_asset',tmp_path/'src');spec['markers']=[];original=visual_image_assets._approved_snapshot
    def replace_after_validation(s,roots):
        path,raw=original(s,roots);Image.new('RGB',(360,240),'black').save(path);return path,raw
    monkeypatch.setattr(visual_image_assets,'_approved_snapshot',replace_after_validation)
    record=render_visual(spec,tmp_path/'out',base_dirs=[tmp_path/'src'])
    with Image.open(tmp_path/'out'/record['png']) as image:assert image.getpixel((100,100))==(200,97,58)


def test_wrong_image_hash_does_not_publish(tmp_path):
    spec=specimen('image_asset',tmp_path/'src');spec['sha256']='0'*64
    with pytest.raises(ValueError,match='hash'):render_visual(spec,tmp_path/'out',base_dirs=[tmp_path/'src'])
    assert not list((tmp_path/'out').iterdir())


def test_tracking_vectors_and_noncolour_skip_cues(tmp_path):
    record=render_visual(base('tracking'),tmp_path);root=ET.parse(tmp_path/record['svg']).getroot()
    unet=render_visual(base('unet'),tmp_path);xml=(tmp_path/unet['svg']).read_text()
    assert 'stroke-dasharray' in xml and 'Skip: same resolution' in svg_text(tmp_path/unet['svg'])
    main=[n for n in root if n.tag.endswith('}polyline') and n.get('stroke')=='#4B776D' and len(n.get('points','').split())==2]
    assert len(main)==2
    for line in main:
        (x,y),(xx,yy)=[tuple(map(float,p.split(','))) for p in line.get('points').split()]
        assert (xx-x,yy-y)==(65,-40)


def test_ambient_notebook_style_does_not_change_output_or_start_tex(tmp_path):
    spec=specimen('plot',tmp_path)
    reference=render_visual(spec,tmp_path/'default')
    with matplotlib.rc_context({'text.usetex':True,'axes.facecolor':'black','figure.facecolor':'purple','lines.linewidth':8,'xtick.labelsize':27}):
        changed=render_visual(spec,tmp_path/'ambient')
        assert matplotlib.rcParams['text.usetex'] is True
    assert changed['png_sha256']==reference['png_sha256']
    assert changed['svg_sha256']==reference['svg_sha256']


def test_plot_many_series_keeps_all_labels_and_shared_axes(tmp_path,monkeypatch):
    from matplotlib.axes import Axes
    observed=[];original=Axes.plot
    def inspect(self,*args,**kwargs):
        observed.append((list(args[0]),list(args[1]),kwargs['label']))
        return original(self,*args,**kwargs)
    monkeypatch.setattr(Axes,'plot',inspect)
    spec=base('plot',title='Synthetic series comparison',x_label='Time (seconds)',y_label='Measured quantity (arbitrary units)',series=[{'x':[0,1,2],'y':[i,i+1,i+2],'label':f'Series {i}: '+'A complete long qualifier retained without shorthand. '*3} for i in range(12)])
    record=render_visual(spec,tmp_path);assert len(record['parts'])>1
    add_visual_panels(Document(),record,spec)
    assert len(observed)==12
    for actual,source in zip(observed,spec['series']):
        assert actual[:2]==(source['x'],source['y'])
        assert ' '.join(actual[2].split())==source['label'].strip()
    texts=[svg_text(tmp_path/p['svg']) for p in record['parts']]
    assert all('shared axes' in text for text in texts)


@pytest.mark.parametrize('size',[(50,1500),(1500,50),(100,100)])
def test_edge_marker_is_readable_and_confined(tmp_path,size):
    directory=tmp_path/'source';directory.mkdir();path=directory/'edge.png'
    Image.new('RGB',size,'white').save(path)
    spec=base('image_asset',src='edge.png',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),license='Original fixture',attribution='Tests',markers=[{'label':'Edge marker','box':[.95,.95,1,1]}])
    record=render_visual(spec,tmp_path/'out',base_dirs=[directory])
    add_visual_panels(Document(),record,spec)
    part=record['parts'][0]
    assert part['minimum_font_px']*min(6.25/part['width_px'],5.8/part['height_px'])*72>=9


def test_badge_does_not_accept_unreadably_thin_image(tmp_path):
    path=tmp_path/'thin.png';Image.new('RGB',(32,1500),'white').save(path)
    spec=base('image_asset',src=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),license='Original fixture',attribution='Tests',markers=[{'label':'Narrow','box':[.5,.5,1,1]}])
    with pytest.raises(ValueError,match='too narrow'):render_visual(spec,tmp_path/'out',base_dirs=[tmp_path])


def test_full_caption_is_not_repeated_on_continuation_pages(tmp_path):
    spec=base('flow',nodes=[{'label':str(i),'detail':'Preserve evidence before deciding.'} for i in range(15)])
    record=render_visual(spec,tmp_path);doc=Document();add_visual_panels(doc,record,spec)
    assert sum(spec['caption'] in p.text for p in doc.paragraphs)==1
    assert any('source conditions are given with part 1' in p.text for p in doc.paragraphs)


def test_renderer_identity_tamper_is_detected(tmp_path):
    record=render_visual(specimen('flow',tmp_path),tmp_path)
    record['renderer']['revision']='changed'
    assert any('identity changed' in error for error in asset_record_errors(record,tmp_path))


def test_data_split_connector_does_not_cross_the_fit_label(tmp_path,monkeypatch):
    from tools import concept_illustrations
    seen=[];original=concept_illustrations._arrow
    def observe(ax,start,end,*args,**kwargs):
        seen.append((start,end));return original(ax,start,end,*args,**kwargs)
    monkeypatch.setattr(concept_illustrations,'_arrow',observe)
    render_visual(base('data_split'),tmp_path)
    assert len(seen)==2
    # Leave the caption's y=.31 line unobstructed instead of drawing a line
    # through the words "fit parameters".
    assert all(not min(a[1],b[1])<=.31<=max(a[1],b[1]) for a,b in seen)


@pytest.mark.parametrize('kind',['concept_map','mind_map'])
def test_maps_use_membership_branches_without_arrow_heads(tmp_path,kind):
    record=render_visual(specimen(kind,tmp_path),tmp_path)
    root=ET.parse(tmp_path/record['svg']).getroot()
    lines=[n for n in root if n.tag.endswith('}polyline')]
    assert len(lines)==3 and all(n.get('stroke')=='#221B16' for n in lines)
    assert 'do not imply causation' in svg_text(tmp_path/record['svg'])


def test_already_numbered_procedure_labels_are_not_double_numbered(tmp_path):
    spec=base('sequence',nodes=[{'label':'Step 1','detail':'Preserve the rule.'},{'label':'Schritt 2','detail':'Continue.'}])
    record=render_visual(spec,tmp_path);text=svg_text(tmp_path/record['svg'])
    assert 'Step 1' in text and '1. Step 1' not in text and '2. Schritt 2' not in text


def test_sentence_content_is_not_a_solid_bold_paragraph(tmp_path):
    record=render_visual(base('sentence_lanes',columns=['Position one','Position two'],rows=[['Retain the entire condition before choosing the method.','Keep the complete explanation.']]),tmp_path)
    texts=[n for n in ET.parse(tmp_path/record['svg']).getroot().iter() if n.tag.endswith('}text')]
    assert any(n.get('font-weight')=='bold' and 'Position' in (n.text or '') for n in texts)
    assert all(n.get('font-weight')=='normal' for n in texts if 'Retain' in (n.text or '') or 'Keep' in (n.text or ''))
