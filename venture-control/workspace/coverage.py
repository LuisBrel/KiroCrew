"""Fail-closed structural coverage review. No AWS calls and no approval authority.

A complete submitted packet still needs native receipt authentication and live
scope verification. PASS text, fresh timestamps and hashes alone are not proof.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any
from collections.abc import Callable, Mapping

STATES = {'PASS', 'FAIL', 'UNKNOWN', 'NOT_RUN', 'NOT_APPLICABLE'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[a-z0-9][a-z0-9._-]{0,127}\Z')
PILLARS = {'Security', 'Operational excellence', 'Reliability', 'Performance efficiency',
           'Cost optimization', 'Sustainability'}
MAX_BYTES = 4 * 1024 * 1024
MAX_CELLS = 15000


class CoverageError(ValueError):
    pass


def _identity(value: object) -> object:
    """Compare reviewer and implementer as the same person/agent despite case or width."""
    return unicodedata.normalize('NFKC', value).casefold().strip() if isinstance(value, str) else value


MAX_RESOURCES_PER_TARGET = 1000
_RESOURCE_ID = re.compile(r'[a-z0-9][a-z0-9._-]{0,63}\Z')


def expand_resource_checks(
    target: dict[str, Any],
    service_checks: Mapping[str, list[str]],
    *,
    required: bool,
    add: Callable[[str, str], None],
    error: type[ValueError] = ValueError,
) -> tuple[list[str], int]:
    """Expand each resource; explicit empty-service inventories require evidence.

    Both fields must be supplied together. An unknown/uncollected service is not
    an empty inventory. A resource digest cannot be replayed for another target
    because the caller binds every cell to the hash of the complete target.
    """
    present = {'resources', 'empty_services'} & set(target)
    if not present:
        return ([target['id'] + ':resource-inventory-missing'] if required else []), 0
    if present != {'resources', 'empty_services'}:
        raise error('resources and empty_services must be supplied together')
    if target['area'] != 'aws':
        raise error('resource inventories belong only to AWS targets')
    resources, empty = target['resources'], target['empty_services']
    if not isinstance(resources, list) or len(resources) > MAX_RESOURCES_PER_TARGET:
        raise error('invalid or oversized resource inventory')
    if (not isinstance(empty, list) or len(empty) > 64
            or any(not isinstance(s, str) for s in empty)
            or len(set(empty)) != len(empty)):
        raise error('invalid empty service inventory')
    declared = set(target['services'])
    if not set(empty) <= declared:
        raise error('empty service was not declared in target inventory')
    ids: set[str] = set()
    references: set[tuple[str, str]] = set()
    populated: set[str] = set()
    validated: list[dict[str, str]] = []
    for resource in resources:
        if not isinstance(resource, dict) or set(resource) != {'id', 'service', 'reference'}:
            raise error('invalid resource fields')
        identity, service, reference = (resource[k] for k in ('id', 'service', 'reference'))
        if (not isinstance(identity, str) or not _RESOURCE_ID.fullmatch(identity)
                or identity in ids):
            raise error('invalid or duplicate resource identity')
        if not isinstance(service, str) or service not in declared:
            raise error('resource service was not declared in target inventory')
        if (not isinstance(reference, str) or not reference or len(reference) > 2048
                or reference != reference.strip() or '*' in reference or '?' in reference
                or any(unicodedata.category(c).startswith('C') for c in reference)):
            raise error('resource reference must be exact, bounded and non-wildcard')
        if (service, reference) in references:
            raise error('duplicate resource reference')
        if reference.startswith('arn:'):
            parts = reference.split(':', 5)
            if (len(parts) != 6 or not re.fullmatch(r'aws(?:-[a-z0-9]+)*', parts[1])
                    or not parts[2] or not parts[5]):
                raise error('malformed resource ARN')
            # Family aliases are narrow, not a universal ARN taxonomy. New
            # namespaces must be added through reviewed catalog maintenance.
            namespaces = {'vpc': {'ec2'}, 'cognito': {'cognito-idp', 'cognito-identity'},
                          'cloudwatch': {'cloudwatch', 'logs'},
                          'eventbridge': {'events'},
                          'apigateway': {'apigateway', 'execute-api'}}
            if parts[2] not in namespaces.get(service, {service}):
                raise error('resource ARN service differs from declared service family')
            account, region = target['scope']['account'], target['scope']['region']
            if parts[4] and parts[4] != account:
                raise error('resource ARN belongs to a different account')
            if parts[3] and parts[3] != region:
                raise error('resource ARN belongs to a different Region')
        ids.add(identity)
        references.add((service, reference))
        populated.add(service)
        validated.append(resource)
    if populated & set(empty):
        raise error('service inventory cannot be both empty and populated')
    missing = declared - populated - set(empty)
    blockers = [target['id'] + ':resource-inventory-incomplete:' + s for s in sorted(missing)]
    count = 0
    for service in sorted(declared):
        # Pagination/access-denied/unsupported discovery must be evidenced, not
        # inferred from an empty list of resource objects.
        add('inventory/' + service + '/enumeration-complete', 'engineering-platform-lead')
        count += 1
    for resource in validated:
        for check in service_checks.get(resource['service'], []):
            add('resource/' + resource['service'] + '/' + resource['id'] + '/' + check, 'engineering-platform-lead')
            count += 1
    return blockers, count


def sha(value: object) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    except (TypeError, ValueError, RecursionError) as exc:
        raise CoverageError('expected finite JSON') from exc
    if len(raw) > MAX_BYTES:
        raise CoverageError('coverage input exceeds bounds')
    return hashlib.sha256(raw).hexdigest()


def _text(value: object, name: str, cap: int = 128) -> str:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > cap:
        raise CoverageError(f'invalid {name}')
    if any(unicodedata.category(c).startswith('C') for c in value):
        raise CoverageError(f'control character in {name}')
    return value


def _time(value: object) -> datetime:
    _text(value, 'timestamp', 64)
    try:
        date = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise CoverageError('invalid timestamp') from exc
    if date.tzinfo is None:
        raise CoverageError('timestamp must have an explicit timezone')
    return date.astimezone(timezone.utc)


def validate_catalog(catalog: object) -> None:
    if not isinstance(catalog, dict) or catalog.get('schema') != 'venture.coverage-catalog.v1':
        raise CoverageError('invalid coverage catalog')
    sha(catalog)
    if type(catalog.get('require_resource_inventory', False)) is not bool:
        raise CoverageError('require_resource_inventory must be a boolean')
    domains = catalog.get('domains')
    services = catalog.get('services')
    if not isinstance(domains, list) or not 1 <= len(domains) <= 64 or not isinstance(services, dict):
        raise CoverageError('invalid catalog collections')
    seen = set()
    for domain in domains:
        if not isinstance(domain, dict) or not isinstance(domain.get('area'), str) or domain.get('area') not in {'aws', 'venture'}:
            raise CoverageError('invalid domain')
        identity = _text(domain.get('id'), 'domain ID')
        if identity in seen or not ID.fullmatch(identity):
            raise CoverageError('duplicate or invalid domain ID')
        seen.add(identity)
        _text(domain.get('owner'), 'review owner')
        _text(domain.get('pillar'), 'pillar')
        if domain.get('evidence_default') != 'NOT_RUN':
            raise CoverageError('catalog must not invent a passed assessment')
        checks = domain.get('checks')
        if not isinstance(checks, list) or not checks or len(checks) > 32:
            raise CoverageError('invalid check list')
        if any(not isinstance(c, str) or not ID.fullmatch(c) for c in checks) or len(set(checks)) != len(checks):
            raise CoverageError('duplicate or invalid check')
    if not PILLARS <= {d.get('pillar') for d in domains if d['area'] == 'aws'}:
        raise CoverageError('an AWS Well-Architected pillar is missing')
    for service, checks in services.items():
        if not isinstance(service, str) or not ID.fullmatch(service) or not isinstance(checks, list) or not checks:
            raise CoverageError('invalid service family')
        if len(checks) > 32 or any(not isinstance(c, str) or not ID.fullmatch(c) for c in checks) or len(checks) != len(set(checks)):
            raise CoverageError('duplicate or invalid service check')


def assess(catalog: object, inventory: object, records: object, *, now: datetime | None = None,
           max_age_hours: int = 24) -> dict[str, Any]:
    """Expand every scoped target into required checks; omissions are explicit gaps."""
    validate_catalog(catalog)
    now = datetime.now(timezone.utc) if now is None else now
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise CoverageError('now must be timezone-aware')
    if type(max_age_hours) is not int or not 1 <= max_age_hours <= 168:
        raise CoverageError('evidence maximum age must be 1..168 hours')
    if not isinstance(inventory, dict) or set(inventory) != {'candidate_sha', 'collected_at', 'complete', 'targets'}:
        raise CoverageError('invalid inventory fields')
    sha(inventory)
    candidate = inventory['candidate_sha']
    if not isinstance(candidate, str) or not re.fullmatch(r'[0-9a-f]{40}', candidate):
        raise CoverageError('candidate must be an exact Git commit SHA')
    age = now - _time(inventory['collected_at'])
    blockers = []
    if inventory['complete'] is not True:
        blockers.append('inventory:incomplete-or-unverified')
    if age < timedelta(0) or age > timedelta(hours=max_age_hours):
        blockers.append('inventory:stale-or-future')
    targets = inventory['targets']
    if not isinstance(targets, list) or not 1 <= len(targets) <= 100:
        raise CoverageError('expected 1..100 scoped targets')
    expected: dict[tuple[str, str], dict[str, str]] = {}
    seen_targets = set()
    resource_cells = 0
    for target in targets:
        base_fields = {'id', 'area', 'scope', 'services'}
        if (not isinstance(target, dict) or not base_fields <= set(target)
                or set(target) - base_fields - {'resources', 'empty_services'}):
            raise CoverageError('invalid target fields')
        identity = _text(target['id'], 'target ID')
        if not ID.fullmatch(identity) or identity in seen_targets:
            raise CoverageError('duplicate or invalid target')
        seen_targets.add(identity)
        area, scope, services = target['area'], target['scope'], target['services']
        if not isinstance(area, str) or area not in {'aws', 'venture'} or not isinstance(scope, dict) or not scope:
            raise CoverageError('target scope is unknown')
        if not isinstance(services, list) or len(services) > 64 or any(not isinstance(s, str) or not ID.fullmatch(s) for s in services) or len(set(services)) != len(services):
            raise CoverageError('invalid target service inventory')
        if area == 'aws':
            if set(scope) != {'account', 'region'} or not isinstance(scope['account'], str) or not re.fullmatch(r'[0-9]{12}', scope['account']):
                raise CoverageError('AWS scope requires the exact account and Region')
            region = _text(scope['region'], 'Region')
            if not (region == 'global' or re.fullmatch(r'[a-z]{2}(?:-[a-z]+)+-[0-9]+', region)):
                raise CoverageError('invalid explicit AWS Region')
            if not services:
                blockers.append(identity + ':service-inventory-empty')
        else:
            if set(scope) != {'repository', 'project'}:
                raise CoverageError('Venture scope requires repository and project')
            _text(scope['repository'], 'repository', 200)
            _text(scope['project'], 'project', 200)
            if {'resources', 'empty_services'} & set(target):
                raise CoverageError('resource inventories belong only to AWS targets')
        scope_sha = sha(target)

        def add_required(check: str, owner: str) -> None:
            if len(expected) >= MAX_CELLS:
                raise CoverageError('expanded coverage exceeds 15000 cells; split the audit scope')
            expected[(identity, check)] = {'scope_sha256': scope_sha, 'owner': owner}

        for domain in catalog['domains']:
            if domain['area'] != area:
                continue
            for check in domain['checks']:
                add_required(domain['id'] + '/' + check, domain['owner'])
        if area == 'aws':
            for service in services:
                if service not in catalog['services']:
                    blockers.append(identity + ':unmapped-service:' + service)
                    continue
                for check in catalog['services'][service]:
                    add_required('service/' + service + '/' + check, 'engineering-platform-lead')
            resource_blockers, count = expand_resource_checks(
                target, catalog['services'],
                required=catalog.get('require_resource_inventory', False),
                add=add_required, error=CoverageError,
            )
            blockers.extend(resource_blockers)
            resource_cells += count
    if not isinstance(records, list) or len(records) > MAX_CELLS:
        raise CoverageError('invalid or oversized evidence list')
    sha(records)
    rows = {}
    fields = {'target', 'check', 'candidate_sha', 'scope_sha256', 'status', 'observed_at',
              'reviewer', 'implementer', 'artifact_sha256', 'receipt', 'exception_reason'}
    for record in records:
        if not isinstance(record, dict) or set(record) != fields:
            raise CoverageError('evidence fields are missing or unknown')
        key = (_text(record['target'], 'target'), _text(record['check'], 'check', 512))
        if key not in expected or key in rows:
            raise CoverageError('unexpected or duplicate evidence cell')
        if not isinstance(record['status'], str) or record['status'] not in STATES:
            raise CoverageError('invalid evidence state')
        for field, cap in (('reviewer', 128), ('implementer', 128), ('receipt', 512), ('artifact_sha256', 64), ('exception_reason', 2000)):
            value = record[field]
            if (not isinstance(value, str) or len(value) > cap or value != value.strip()
                    or any(unicodedata.category(c).startswith('C') for c in value)):
                raise CoverageError('invalid evidence ' + field)
        if record['status'] in {'PASS', 'NOT_APPLICABLE'}:
            _text(record['reviewer'], 'reviewer')
            _text(record['implementer'], 'implementer')
        rows[key] = record
    gaps = []
    submitted_passes = 0
    submitted_exceptions = 0
    for key, requirement in expected.items():
        record = rows.get(key)
        reason = None
        if record is None:
            reason = 'NOT_RUN'
        elif record['candidate_sha'] != candidate or record['scope_sha256'] != requirement['scope_sha256']:
            reason = 'WRONG_SCOPE_OR_CANDIDATE'
        elif record['status'] not in {'PASS', 'NOT_APPLICABLE'}:
            reason = record['status']
        else:
            evidence_age = now - _time(record['observed_at'])
            if evidence_age < timedelta(0) or evidence_age > timedelta(hours=max_age_hours):
                reason = 'STALE_OR_FUTURE'
            elif record['reviewer'] != requirement['owner']:
                reason = 'WRONG_REVIEW_OWNER'
            elif _identity(record['reviewer']) == _identity(record['implementer']):
                reason = 'SELF_REVIEW'
            elif not isinstance(record['artifact_sha256'], str) or not HEX.fullmatch(record['artifact_sha256']):
                reason = 'MISSING_ARTIFACT_DIGEST'
            elif not isinstance(record['receipt'], str) or not record['receipt'].strip() or len(record['receipt']) > 512:
                reason = 'MISSING_HOST_RECEIPT'
            elif record['status'] == 'NOT_APPLICABLE' and (not isinstance(record['exception_reason'], str) or not record['exception_reason'].strip()):
                reason = 'UNJUSTIFIED_EXCEPTION'
            elif record['status'] == 'NOT_APPLICABLE':
                submitted_exceptions += 1
            else:
                submitted_passes += 1
        if reason:
            gaps.append({'target': key[0], 'check': key[1], 'gap': reason})
    return {'schema': 'venture.coverage-report.v1', 'candidate_sha': candidate,
            'catalog_sha256': sha(catalog), 'inventory_sha256': sha(inventory),
            'required_cells': len(expected), 'resource_cells': resource_cells,
            'resource_inventory_required': catalog.get('require_resource_inventory', False),
            'submitted_passes': submitted_passes,
            'submitted_exceptions': submitted_exceptions, 'gaps': gaps, 'blockers': blockers,
            'status': 'blocked' if gaps or blockers else 'ready-for-host-verification',
            'receipt_authenticity': 'not-verified-here', 'inventory_authenticity': 'not-verified-here',
            'write_authorized': False, 'secure': None}
