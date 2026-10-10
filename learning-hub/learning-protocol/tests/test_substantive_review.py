"""Findings stay addressable and unapproved; concrete proofread defects regress."""
import copy,json,math
from pathlib import Path
import numpy as np
import pytest
from docx import Document
from tools.review_inventory import prepare,presentation_inventory,validate_response
from tools.math_omml import looks_like_math,split_legacy_math
from tools.gen_utils import add_rich_text


def course():
    return {'meta':{'course_code':'FIXTURE'},'units':[{'number':'1','title':'Unit',
        'sections':[{'number':'1.1','title':'Lesson','summary':'Read this.',
            'practice_problems':[{'question':'One plus one?','answer':'2','correct':0}],
            'visuals':[{'title':'A labelled shape','nodes':[{'label':'Pupil','value':2}]}]}]}]}


def test_review_inventory_includes_display_labels_and_numeric_answer_choices():
    data=course();before=copy.deepcopy(data);fields=presentation_inventory(data)
    assert fields['/units/0/sections/0/title']=='Lesson'
    assert fields['/units/0/sections/0/practice_problems/0/correct']=='0'
    assert fields['/units/0/sections/0/visuals/0/nodes/0/label']=='Pupil'
    packets,manifest=prepare(data,'fixture')
    assert set(manifest['fields'])==set(fields) and data==before
    assert 'not reviewed facts' in manifest['meaning']


def response(packet):
    return {'reviewed_ids':[r['id'] for r in packet['records']], 'findings':[],
        'limitations':'Screened only; no independent factual certification.','exhausted':True}


@pytest.mark.parametrize('bad',[None,[],[{}],['foreign'],[1]])
def test_malformed_review_ids_never_pass_or_crash(bad):
    packet=prepare(course(),'fixture')[0][0];answer=response(packet)
    answer['reviewed_ids']=bad
    assert validate_response(packet,answer)


def test_source_or_response_mutation_is_rejected():
    packet=prepare(course(),'fixture')[0][0];answer=response(packet)
    assert not validate_response(packet,answer)
    packet['records'][0]['fields'][0]['text']='Changed after review'
    assert validate_response(packet,answer)
    packet=prepare(course(),'fixture')[0][0];answer=response(packet);answer['approved']=True
    assert validate_response(packet,answer)


def test_invented_evidence_is_not_accepted_as_supplied_support():
    packet=prepare(course(),'fixture')[0][0];record=packet['records'][0]
    field=record['fields'][0];answer=response(packet)
    answer['findings']=[{'record_id':record['id'],'field':field['path'],'quote':field['text'],
        'issue_type':'teaching','reason':'Candidate concern','suggested_fix':'Review it',
        'basis':'provided_evidence'}]
    assert any('No supplied evidence' in e for e in validate_response(packet,answer))


@pytest.mark.parametrize('text',['f/4','f/8','f/4 and f/8','Rearrange to v = f u/(u - f).','P = 1/0.10 = 10 dioptres.','I/O'])
def test_ordinary_words_and_f_stops_are_not_whole_guessed_equations(text):
    assert not looks_like_math(text)
    for is_math,part in split_legacy_math(text):
        if is_math:
            assert 'Rearrange' not in part and 'dioptres' not in part and part not in ('f/4','f/8','I/O')


def test_explicit_fraction_markup_still_renders_as_native_math():
    doc=Document();paragraph=doc.add_paragraph();add_rich_text(paragraph,'Explicit $f/4$ here.',auto_math=True)
    assert paragraph._p.xpath('.//m:oMath')
    assert 'Explicit ' in paragraph.text and ' here.' in paragraph.text


@pytest.mark.parametrize('bits',[0,1,5,7,8,9,14,16,17,31])
def test_packed_bytes_round_up_independently_of_pixel_or_bit_count(bits):
    payload=np.zeros(bits,dtype=np.uint8)
    assert np.packbits(payload).nbytes==math.ceil(bits/8)


def test_row_padding_is_a_separate_storage_assumption():
    image=np.zeros((3,3),dtype=np.uint8)
    assert np.packbits(image,axis=None).nbytes==2
    assert np.packbits(image,axis=1).nbytes==3
