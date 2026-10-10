import copy
import json
from pathlib import Path
import zipfile
from docx import Document
from PIL import Image
import pytest
from tests.host_caps import symlink_to
from tools.reproducible_build import normalize_docx,digest,key
from tools.render_pipeline import evidence_errors
from tools.visual_assets import render_visual
from tools.visual_image_assets import locate,issues
from tools.visual_content_checks import checks
from tools.enrich_visual_curricula import enrich
from tools.pedagogy_quality import clean_generated_scaffolds,report
import importlib.util as _importlib_util
import pytest as _pytest
NEEDS_MATPLOTLIB = _pytest.mark.skipif(_importlib_util.find_spec('matplotlib') is None,
                                       reason='draws with matplotlib (learning-hub/requirements.txt)')
ROOT=Path(__file__).resolve().parents[1]


def minimal_visual(kind='eye_optics'):
    return {'id':'v1','kind':kind,'title':'Mechanism','purpose':'Explain a specific relation',
            'caption':'Synthetic schematic','alt_text':'A described relation',
            'question':'What changes?','answer':'The described transformation.'}


def test_docx_bytes_are_stable_and_prose_survives(tmp_path):
    doc=Document();doc.add_paragraph('Keep this exact sentence and £3.50.')
    a=tmp_path/'a.docx';b=tmp_path/'b.docx';doc.save(a);doc.save(b)
    normalize_docx(a);normalize_docx(b)
    assert a.read_bytes()==b.read_bytes()
    assert Document(a).paragraphs[0].text=='Keep this exact sentence and £3.50.'
    before=a.read_bytes();normalize_docx(a);assert before==a.read_bytes()
    with zipfile.ZipFile(a) as z:
        assert len({i.date_time for i in z.infolist()})==1


def test_epoch_must_be_valid_zip_timestamp(tmp_path):
    path=tmp_path/'a.docx';Document().save(path)
    with pytest.raises(ValueError):normalize_docx(path,0)


@NEEDS_MATPLOTLIB
@pytest.mark.parametrize('kind',['eye_optics','frequency_pair','room_prepositions','case_roles','stack_frames','data_split','metric_grid','cafe_menu','sample_comparison','sampling_grid','acquisition_comparison'])
def test_illustrations_are_repeatable_and_editable(kind,tmp_path):
    spec=minimal_visual(kind);before=copy.deepcopy(spec)
    a=render_visual(spec,tmp_path/'a');b=render_visual(spec,tmp_path/'b')
    assert spec==before
    assert a['png_sha256']==b['png_sha256']
    assert (tmp_path/'a'/a['svg']).read_bytes()==(tmp_path/'b'/b['svg']).read_bytes()
    assert Image.open(a['path']).width>1000


def test_asset_requires_correct_hash_attribution_and_bounded_path(tmp_path):
    source=tmp_path/'source.png';Image.new('RGB',(30,20)).save(source)
    spec={**minimal_visual('image_asset'),'src':'source.png','sha256':digest(source),
          'license':'Original authored example','attribution':'Learning Protocol'}
    assert locate(spec,[tmp_path])==source
    assert issues({**spec,'src':'../source.png'})
    with pytest.raises(ValueError,match='hash'):locate({**spec,'sha256':'0'*64},[tmp_path])
    with pytest.raises(ValueError):locate({**spec,'src':'https://example.invalid/a.png'},[tmp_path])


def test_asset_symlink_escape_fails(tmp_path):
    root=tmp_path/'root';root.mkdir();source=tmp_path/'outside.png';Image.new('RGB',(20,20)).save(source)
    symlink_to(root/'escape.png', source)
    spec={**minimal_visual('image_asset'),'src':'escape.png','sha256':digest(source),'license':'original','attribution':'test'}
    with pytest.raises(FileNotFoundError):locate(spec,[root])


def test_duplicate_visual_ids_in_studios_are_rejected():
    v=minimal_visual()
    package={'units':[{'sections':[{'visuals':[v],'learning_studios':[{'visuals':[v]}]}]}]}
    assert any('Duplicate' in x for x in checks(package))


def test_placement_must_reference_real_source_block():
    v={**minimal_visual(),'placement':{'field':'explanation','after_block':9}}
    p={'units':[{'sections':[{'explanation':'One sentence.','visuals':[v]}]}]}
    assert any('placement' in x for x in checks(p))


def evidence(tmp_path):
    # A real one-page PDF: the receipt check opens the file and compares its actual
    # page count, so fixture bytes that are not a PDF are correctly refused.
    render=tmp_path/'render';render.mkdir();pdf=render/'a.pdf'
    import pymupdf
    with pymupdf.open() as document:
        document.new_page();document.save(pdf)
    identity={'dpi':110,'renderer_version':'test'}
    return {'docx_sha256':'doc','pdf_name':'a.pdf','pdf_sha256':digest(pdf),'pages':1,
            'geometry_issue_pages':0,'structure_pass':True,'toolchain':identity,'toolchain_sha256':key(identity)}


def test_evidence_checks_share_fail_closed_rules(tmp_path):
    r=evidence(tmp_path);assert not evidence_errors(r,docx_hash='doc',assets=tmp_path,verify_toolchain=False)
    for change in ({'geometry_issue_pages':1},{'structure_pass':False},{'docx_sha256':'stale'},
                   {'pdf_name':'../../secret.pdf'},{'pages':True},{'toolchain_sha256':'changed'}):
        assert evidence_errors({**r,**change},docx_hash='doc',assets=tmp_path,verify_toolchain=False)


def test_cleaner_removes_only_known_generated_templates():
    s={'summary':'Retain every claim.','intuition':'Start with this mental anchor from the retained lesson: X',
       'method_selection':['Use this section when the task matches its recognition cue.','Use the denominator of predicted positives for precision.']}
    clean_generated_scaffolds(s)
    assert s['summary']=='Retain every claim.'
    assert 'intuition' not in s
    assert s['method_selection']==['Use the denominator of predicted positives for precision.']


@pytest.mark.parametrize('slug',['introduction_to_computer_vision','python_zero_to_ml_ai','german_a1_b2_researched'])
def test_curriculum_enrichment_is_idempotent_and_keeps_source_fields(slug):
    p=json.loads((ROOT/'input'/slug/'study_package.json').read_text());before=copy.deepcopy(p)
    enriched=enrich(p,slug)
    assert before==p
    assert enrich(enriched,slug)==enriched
    assert not report(enriched)['generic_scaffolds']
    for old,new in zip([s for u in p['units'] for s in u['sections']], [s for u in enriched['units'] for s in u['sections']]):
        for field in ('number','title','summary','explanation','deep_dive','source_refs','worked_examples','practice_problems'):
            assert old.get(field)==new.get(field),(slug,field)


def test_missing_source_depth_is_not_silently_filled():
    from tools.pedagogy_quality import issues
    assert issues({'summary':'A heading only.'})


def test_worked_rows_do_not_split_and_extra_cells_are_not_lost():
    from tools.gen_utils import add_steps_table,add_table_with_header
    d=Document();t=add_steps_table(d,[{'work':'Explain one result.','format':'text','reason':'It follows from the stated assumption.'}])
    assert t.rows[1]._tr.xpath('./w:trPr/w:cantSplit')
    with pytest.raises(ValueError,match='cells'):
        add_table_with_header(d,['A'],[['one','two']])


def test_renderer_identity_changes_with_dpi_or_font_record():
    from tools.reproducible_build import key
    identity={'renderer_version':'1','dpi':110,'font_files':{'a.ttf':'one'}}
    assert key(identity)!=key({**identity,'dpi':140})
    assert key(identity)!=key({**identity,'font_files':{'a.ttf':'two'}})


def test_clean_cache_preserves_guides_sources_and_symlink_targets(tmp_path):
    from tools.clean_build_cache import candidates
    for name in ['tools/__pycache__','output/__pycache__','workspaces/__pycache__','.venv/__pycache__']:
        (tmp_path/name).mkdir(parents=True)
    assert [p.relative_to(tmp_path).as_posix() for p in candidates(tmp_path)]==['tools/__pycache__']


@NEEDS_MATPLOTLIB
def test_inline_illustration_renders_once_and_both_text_fields_survive(tmp_path):
    from tools.build_docs import BuildContext
    from tools.unified_study_guide import build_unified_guide
    from tests.test_comprehensive_unified_standard import sample
    from tools.enrich_unified_courses import universalize
    p=sample();sec=p['units'][0]['sections'][0]
    sec.update(explanation='First mechanism paragraph.',deep_dive='A distinct deeper qualification.')
    sec['visuals']=[{**minimal_visual(),'placement':{'field':'explanation','after_block':0}}]
    p=universalize(p,'sample')
    directory=tmp_path/'course';directory.mkdir()
    doc=build_unified_guide(p,BuildContext(p,[tmp_path,directory]))
    body='\n'.join(x.text for x in doc.paragraphs)
    assert 'First mechanism paragraph.' in body and 'A distinct deeper qualification.' in body
    manifest=json.loads((directory/'assets/visual_manifest.json').read_text())
    assert sum(v['id']=='v1' for v in manifest['visuals'])==1
