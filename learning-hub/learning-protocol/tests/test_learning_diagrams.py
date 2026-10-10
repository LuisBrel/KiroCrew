from pathlib import Path
import json
import pytest
from tools.visual_assets import render_visual, visual_issues
import importlib.util as _importlib_util
import pytest as _pytest
NEEDS_MATPLOTLIB = _pytest.mark.skipif(_importlib_util.find_spec('matplotlib') is None,
                                       reason='draws with matplotlib (learning-hub/requirements.txt)')
ROOT=Path(__file__).resolve().parents[1]

@NEEDS_MATPLOTLIB
@pytest.mark.parametrize('corpus',['german-a1-b2','python-zero-to-ai'])
def test_every_new_diagram_renders_with_editable_source(tmp_path,corpus):
    data=json.loads((ROOT/'knowledge'/corpus/'annotated-studios.json').read_text())
    for studio in data['studios']:
        for spec in studio['visuals']:
            assert visual_issues(spec)==[],studio['id']
            result=render_visual(spec,tmp_path)
            assert all((tmp_path/result[key]).is_file() for key in ('png','svg','specification'))


def test_unknown_reference_endpoint_is_rejected():
    spec={'id':'bad','kind':'reference_graph','title':'T','purpose':'P','caption':'C','alt_text':'A',
          'names':[{'id':'a','label':'a'}],'objects':[{'id':'b','label':'b'}],
          'links':[{'from':'a','to':'missing'}]}
    assert any('endpoint' in e for e in visual_issues(spec))


def test_sentence_columns_require_consistent_rows():
    spec={'id':'bad','kind':'sentence_lanes','title':'T','purpose':'P','caption':'C','alt_text':'A',
          'columns':['first','verb','remainder'],'rows':[['only','two']]}
    assert any('match columns' in e for e in visual_issues(spec))


@NEEDS_MATPLOTLIB
def test_all_maintained_python_studios_match_their_independent_output_oracle():
    from tools.verify_annotated_studios import verify
    report=verify()
    assert len(report['checks'])==12
    assert report['passed'],report


def test_calculated_cv_graphs_match_the_stated_models():
    import math
    from tools.cv_reading_visuals import apply
    sections={'1.2':{'source_refs':[]},'2.2':{'source_refs':[]}}
    apply(sections)
    fov=sections['1.2']['visuals'][0]['series']
    index=fov[0]['x'].index(50.0)
    assert fov[0]['y'][index]==pytest.approx(39.59775270904986)
    assert all(a>b for a,b in zip(fov[0]['y'],fov[1]['y']))
    phase=sections['2.2']['visuals'][0]['series']
    assert phase[0]['y'][0]==pytest.approx(0)
    assert phase[1]['y'][0]==pytest.approx(1)
    apply(sections)
    assert len(sections['1.2']['visuals'])==1
