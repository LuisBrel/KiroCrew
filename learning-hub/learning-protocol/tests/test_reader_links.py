"""Link geometry, target boundaries, serialization and publication regressions."""
import copy
import json
from pathlib import Path
import pymupdf as fitz
import pytest
from tools.reader_links import page_annotations,web_destination,validate_inventory,inventory_digest
from tools.guide_progress_reader import inspect_html,json_script
from tools import guide_progress as gp
from tests.test_guide_progress_delivery import package


def linked_pdf():
    document=fitz.open()
    for _ in range(2):document.new_page(width=300,height=400)
    page=document[0]
    page.insert_text((30,60),'Answer / correction')
    page.insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(30,45,170,65),'page':1,'to':fitz.Point(20,200)})
    page.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(30,90,170,110),'uri':'https://example.org/lesson?a=1#ref'})
    page.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(30,120,170,140),'uri':'javascript:alert(1)'})
    page.insert_link({'kind':fitz.LINK_LAUNCH,'from':fitz.Rect(30,150,170,170),'file':'/private/data'})
    return fitz.open(stream=document.tobytes(),filetype='pdf')


def test_real_pdf_preserves_geometry_and_only_safe_destinations():
    document=linked_pdf();rows=page_annotations(document[0],2)
    assert len(rows)==2
    assert rows[0]['page']==2 and rows[0]['y']==0.5
    assert rows[0]['box']==pytest.approx([0.1,0.1125,140/300,0.05],abs=1e-6)
    assert rows[0]['label']=='Answer / correction'
    assert rows[1]['url']=='https://example.org/lesson?a=1#ref'
    assert validate_inventory([rows,[]],2)['internal_links']==1


@pytest.mark.parametrize('url',['javascript:alert(1)','file:///private/data','//example.org','ftp://example.org',
    'https://user:secret@example.org','https://example.org\\evil','https://example.org/has space',
    'https://example.org/\nnext','https://example.org/\x7f','https://example.org:bad/',None,[], 'https://'+('a'*2050)])
def test_unsafe_or_ambiguous_uri_is_not_activated(url):
    assert web_destination(url) is None


def test_rotated_or_wrong_page_inventory_fails_explicitly():
    document=linked_pdf()
    with pytest.raises(ValueError):page_annotations(document[0],3)
    document[0].set_rotation(90)
    with pytest.raises(ValueError,match='unrotated'):page_annotations(document[0],2)


@pytest.mark.parametrize('key,value',[('page',0),('page',True),('page',3),('y',float('nan')),
    ('box',[.9,.1,.2,.2]),('box',[0,0,True,1]),('label',None),('url','file:///x')])
def test_malformed_overlay_is_rejected(key,value):
    row={'box':[.1,.1,.3,.05],'page':2,'y':.5,'label':'Answer'}
    row[key]=value
    with pytest.raises(ValueError):validate_inventory([[row],[]],2)


def test_saved_links_require_unique_intact_inventory(tmp_path):
    manifest=gp.make_manifest(package());state=gp.initial_state(manifest)
    links=[[{'box':[.1,.1,.3,.05],'page':2,'y':.5,'label':'Answer'}],[]]
    data={'reader_profile':'offline-links-v2','manifest':manifest,'state':state,
        'summary':gp.summary(manifest,state),'page_count':2,'links_sha256':inventory_digest(links)}
    progress='<script id="learning-progress-data" type="application/json">'+json_script(data)+'</script>'
    inventory='<script id="guide-links-data" type="application/json">'+json_script(links)+'</script>'
    path=tmp_path/'guide.html';path.write_text(progress+inventory)
    assert inspect_html(path)['links']['internal_links']==1
    for invalid in (progress,progress+inventory+inventory,progress+inventory.replace('"page":2','"page":1')):
        path.write_text(invalid)
        with pytest.raises(ValueError):inspect_html(path)


def test_profile_cannot_publish_with_old_browser_receipt(tmp_path,monkeypatch):
    from tests.test_release_bundle import interactive_fixture
    from tools import release_bundle as rb
    html,receipt,doc=interactive_fixture(tmp_path,monkeypatch)
    source=json.loads(html.read_text().split('>')[1].split('<')[0])
    source['reader_profile']='offline-links-v2'
    html.write_text('<script id="learning-progress-data" type="application/json">'+json.dumps(source)+'</script>')
    report=json.loads(receipt.read_text());report['source_sha256']=rb.digest(html);receipt.write_text(json.dumps(report))
    with pytest.raises(ValueError,match='browser'):rb.interactive_record(html,receipt,doc)
