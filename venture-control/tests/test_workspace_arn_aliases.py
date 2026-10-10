"""Documented AWS ARN namespaces need not equal our review family names."""
from __future__ import annotations

import pytest
from test_workspace_resource_coverage import C, CATALOG, NOW, inventory


@pytest.mark.parametrize('family,namespace,resource', [
    ('eventbridge', 'events', 'rule/example'),
    ('eventbridge', 'events', 'event-bus/example'),
    ('apigateway', 'execute-api', 'api-id/stage/GET/example'),
])
def test_documented_service_aliases_expand_without_authorizing(family, namespace, resource):
    inv = inventory()
    inv['targets'][0].update(services=[family], empty_services=[], resources=[{
        'id': 'resource-one', 'service': family,
        'reference': f'arn:aws:{namespace}:eu-west-1:123456789012:{resource}',
    }])
    report = C.assess(CATALOG, inv, [], now=NOW)
    assert report['blockers'] == []
    assert report['resource_cells'] == 3
    assert report['status'] == 'blocked'  # actual evidence remains missing
    assert report['write_authorized'] is False
