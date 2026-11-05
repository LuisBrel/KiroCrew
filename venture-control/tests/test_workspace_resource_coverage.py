"""Resource-granular regression tests using synthetic scope, never live AWS."""
from __future__ import annotations

import copy
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location('resource_coverage_test_subject', ROOT/'workspace/coverage.py')
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
CATALOG = json.loads((ROOT/'workspace/coverage.v1.json').read_text())
NOW = datetime(2026, 9, 18, 15, tzinfo=timezone.utc)


def inventory():
    return {'candidate_sha': 'a'*40, 'collected_at': NOW.isoformat(), 'complete': True,
            'targets': [{'id': 'aws-test', 'area': 'aws',
                         'scope': {'account': '123456789012', 'region': 'eu-west-1'},
                         'services': ['s3', 'lambda'], 'empty_services': ['lambda'],
                         'resources': [{'id':'bucket-one', 'service':'s3',
                                        'reference':'arn:aws:s3:::synthetic-one'},
                                       {'id':'bucket-two', 'service':'s3',
                                        'reference':'arn:aws:s3:::synthetic-two'}]}]}


def evidence(inv):
    gaps = C.assess(CATALOG, inv, [], now=NOW)['gaps']
    targets = {t['id']: t for t in inv['targets']}
    owners = {d['id']: d['owner'] for d in CATALOG['domains']}
    return [dict(target=g['target'], check=g['check'], candidate_sha=inv['candidate_sha'],
                 scope_sha256=C.sha(targets[g['target']]), status='PASS', observed_at=NOW.isoformat(),
                 reviewer=owners.get(g['check'].split('/')[0], 'engineering-platform-lead'),
                 implementer='separate-test-author', artifact_sha256='b'*64,
                 receipt='synthetic-test-receipt-not-authenticated', exception_reason='') for g in gaps]


def test_catalog_requires_resource_evidence():
    assert CATALOG['require_resource_inventory'] is True
    C.validate_catalog(CATALOG)


def test_each_bucket_has_separate_checks_and_enumeration_is_required():
    result = C.assess(CATALOG, inventory(), [], now=NOW)
    paths = {g['check'] for g in result['gaps']}
    assert all(f'resource/s3/{bucket}/{check}' in paths
               for bucket in ('bucket-one', 'bucket-two') for check in CATALOG['services']['s3'])
    assert 'inventory/lambda/enumeration-complete' in paths
    assert 'inventory/s3/enumeration-complete' in paths
    assert result['resource_cells'] == 6
    assert result['status'] == 'blocked'


def test_complete_resource_packet_still_cannot_authorize_or_certify():
    inv = inventory()
    result = C.assess(CATALOG, inv, evidence(inv), now=NOW)
    assert result['status'] == 'ready-for-host-verification'
    assert result['gaps'] == result['blockers'] == []
    assert result['write_authorized'] is False and result['secure'] is None
    assert result['receipt_authenticity'] == result['inventory_authenticity'] == 'not-verified-here'


def test_service_only_inventory_cannot_claim_new_catalog_complete():
    inv = inventory(); t = inv['targets'][0]
    del t['resources']; del t['empty_services']
    result = C.assess(CATALOG, inv, evidence(inv), now=NOW)
    assert result['status'] == 'blocked' and 'aws-test:resource-inventory-missing' in result['blockers']


def test_omitted_service_resources_are_not_treated_as_empty():
    inv = inventory(); inv['targets'][0]['empty_services'] = []
    result = C.assess(CATALOG, inv, [], now=NOW)
    assert 'aws-test:resource-inventory-incomplete:lambda' in result['blockers']


def test_resource_change_invalidates_old_target_receipts():
    inv = inventory(); receipts = evidence(inv)
    inv['targets'][0]['resources'][0]['reference'] = 'arn:aws:s3:::changed-synthetic-bucket'
    result = C.assess(CATALOG, inv, receipts, now=NOW)
    assert all(g['gap'] == 'WRONG_SCOPE_OR_CANDIDATE' for g in result['gaps'])


@pytest.mark.parametrize('field,value', [
    ('id',''),('id',False),('id','../x'),('id','a'*65),('id','UPPER'),
    ('service','unlisted-service'),('service',[]),('reference',''),('reference',None),
    ('reference',' s3-id'),('reference','s3-*'),('reference','s3-?'),
    ('reference','x'*2049),('reference','x\x00'),('reference','x\u200b'),
    ('reference','x\x7f'),('reference','x\ud800'),('reference','arn:aws:s3'),
    ('reference','arn:bogus:s3:::name'),('reference','arn:aws:s3:::')])
def test_malformed_resource_is_named_failure(field,value):
    inv = inventory(); inv['targets'][0]['resources'][0][field] = value
    with pytest.raises(C.CoverageError): C.assess(CATALOG, inv, [], now=NOW)


@pytest.mark.parametrize('reference', [
    'arn:aws:lambda:eu-west-1:999999999999:function:test',
    'arn:aws:lambda:us-east-1:123456789012:function:test'])
def test_arn_scope_mismatch_is_rejected(reference):
    inv=inventory(); target=inv['targets'][0]
    target['resources'][0].update(reference=reference, service='lambda')
    target['empty_services']=[]
    with pytest.raises(C.CoverageError, match='different'): C.assess(CATALOG, inv, [], now=NOW)


@pytest.mark.parametrize('scope,value', [('account','١٢٣٤٥٦٧٨٩٠١٢'),('region','eu-west-١')])
def test_unicode_digit_scope_is_not_accepted(scope,value):
    inv=inventory(); inv['targets'][0]['scope'][scope]=value
    with pytest.raises(C.CoverageError): C.assess(CATALOG, inv, [], now=NOW)


@pytest.mark.parametrize('kind', ['duplicate-id','duplicate-ref','empty-and-populated','missing-field',
                                  'unknown-field','partial-inventory','wrong-list','duplicate-empty',
                                  'foreign-empty','unhashable-empty'])
def test_inventory_conflicts_fail_before_any_verdict(kind):
    inv=inventory(); t=inv['targets'][0]
    if kind=='duplicate-id': t['resources'][1]['id']=t['resources'][0]['id']
    elif kind=='duplicate-ref': t['resources'][1]['reference']=t['resources'][0]['reference']
    elif kind=='empty-and-populated': t['empty_services'].append('s3')
    elif kind=='missing-field': del t['resources'][0]['service']
    elif kind=='unknown-field': t['resources'][0]['trusted']=True
    elif kind=='partial-inventory': del t['empty_services']
    elif kind=='wrong-list': t['resources']={}
    elif kind=='duplicate-empty': t['empty_services']=['lambda','lambda']
    elif kind=='foreign-empty': t['empty_services']=['rds']
    elif kind=='unhashable-empty': t['empty_services']=[[]]
    with pytest.raises(C.CoverageError): C.assess(CATALOG, inv, [], now=NOW)


def test_overlarge_inventory_is_rejected():
    inv=inventory(); inv['targets'][0]['resources']*=501
    with pytest.raises(C.CoverageError, match='oversized'): C.assess(CATALOG, inv, [], now=NOW)


def test_cells_bound_prevents_a_small_inventory_amplifying_unbounded_output(monkeypatch):
    monkeypatch.setattr(C,'MAX_CELLS',3)
    with pytest.raises(C.CoverageError, match='split'): C.assess(CATALOG, inventory(), [], now=NOW)


def test_unmapped_service_remains_blocked_even_with_resource_record():
    inv=inventory(); t=inv['targets'][0]
    t['services'].append('new-unknown-service')
    t['empty_services'].append('new-unknown-service')
    result=C.assess(CATALOG, inv, evidence(inv), now=NOW)
    assert result['status']=='blocked' and any('unmapped-service' in b for b in result['blockers'])


@pytest.mark.parametrize('bad', [None,False,[],{},1])
def test_catalog_pillar_shape_is_reported_not_unhandled(bad):
    cat=copy.deepcopy(CATALOG);cat['domains'][0]['pillar']=bad
    with pytest.raises(C.CoverageError): C.validate_catalog(cat)


@pytest.mark.parametrize('bad', ['true',1,None,[],{}])
def test_inventory_policy_requires_a_literal_boolean(bad):
    cat=copy.deepcopy(CATALOG);cat['require_resource_inventory']=bad
    with pytest.raises(C.CoverageError): C.validate_catalog(cat)


def test_venture_targets_reject_cloud_resource_fields():
    inv=inventory(); t=inv['targets'][0]
    t.update(area='venture',scope={'repository':'example/project','project':'synthetic'})
    with pytest.raises(C.CoverageError): C.assess(CATALOG, inv, [], now=NOW)


def test_control_characters_cannot_hide_in_evidence_receipts():
    inv=inventory(); records=evidence(inv);records[0]['receipt']='host\u200breceipt'
    with pytest.raises(C.CoverageError): C.assess(CATALOG, inv, records, now=NOW)


def test_existing_catalog_is_compatible_but_reports_resource_inventory_not_required():
    cat=copy.deepcopy(CATALOG);cat.pop('require_resource_inventory')
    inv=inventory(); t=inv['targets'][0]; t.pop('resources'); t.pop('empty_services')
    result=C.assess(cat, inv, [], now=NOW)
    assert result['resource_inventory_required'] is False and result['resource_cells']==0
    assert result['write_authorized'] is False


@pytest.mark.parametrize("reference", [
    "arn:awsevil:s3:::bucket", "arn:aws-:s3:::bucket",
    "arn:aws:lambda:eu-west-1:123456789012:function:other",
])
def test_arn_namespace_cannot_borrow_another_service(reference):
    inv = inventory()
    inv['targets'][0]['resources'][0]['reference'] = reference
    with pytest.raises(C.CoverageError):
        C.assess(CATALOG, inv, [], now=NOW)


@pytest.mark.parametrize('family,namespace,resource', [
    ('vpc','ec2','vpc/vpc-123'),
    ('cognito','cognito-idp','userpool/eu-west-1_example'),
    ('cognito','cognito-identity','identitypool/eu-west-1:example'),
    ('cloudwatch','logs','log-group:/example'),
    ('cloudwatch','cloudwatch','alarm:example'),
    ('lambda','lambda','function:example'),
])
def test_documented_namespace_aliases_remain_usable(family,namespace,resource):
    inv=inventory(); target=inv['targets'][0]
    target.update(services=[family],empty_services=[],resources=[{
        'id':'resource-one','service':family,
        'reference':f'arn:aws:{namespace}:eu-west-1:123456789012:{resource}'}])
    report=C.assess(CATALOG,inv,[],now=NOW)
    assert report['blockers']==[] and report['resource_cells']==3
    assert report['write_authorized'] is False


@pytest.mark.parametrize('invalid_now',[False,0,'now'])
def test_invalid_clock_is_not_silently_replaced(invalid_now):
    with pytest.raises(C.CoverageError):
        C.assess(CATALOG,inventory(),[],now=invalid_now)
