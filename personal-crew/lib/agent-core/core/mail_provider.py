"""Provider-neutral mail tools using the existing Executor and delivery ledger.

No credentials, DB creation, approval resolution, host registration or network
operation occurs on import. Only a claimed, exact owner approval can reach the
injected transport. Durable reservation precedes credential access and sending.
"""
from __future__ import annotations

from datetime import datetime, timezone
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime
import hashlib
import json
import re
import sqlite3
import uuid
from typing import Any, Callable

from core.tools import Tool

Transport = Callable[[EmailMessage, list[str]], dict[str, Any]]
ADDRESS = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}\Z")
PUBLIC = frozenset({'to', 'cc', 'bcc', 'subject', 'body', 'in_reply_to', 'references', 'attachments'})


def _stamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _header(value: Any, maximum: int) -> str:
    if not isinstance(value, str) or len(value) > maximum or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('invalid_mail_header')
    return value


def _addresses(values: Any) -> list[str]:
    if not isinstance(values, list) or len(values) > 10:
        raise ValueError('invalid_recipients')
    if any(not isinstance(v, str) or len(v) > 254 or not ADDRESS.fullmatch(v) for v in values):
        raise ValueError('invalid_address')
    return values


def _prepare(args: dict[str, Any], account: str, message_id: str) -> tuple[EmailMessage, list[str]]:
    to = _addresses(args.get('to', []))
    cc = _addresses(args.get('cc', []))
    bcc = _addresses(args.get('bcc', []))
    envelope = to + cc + bcc
    if not to or not 1 <= len(envelope) <= 10 or len(set(envelope)) != len(envelope):
        raise ValueError('recipient_count_or_duplicates')
    if args.get('attachments', []) != []:
        raise ValueError('attachments_not_supported_by_this_adapter')
    body = args.get('body')
    if not isinstance(body, str) or len(body) > 20000:
        raise ValueError('body_size')
    message = EmailMessage(policy=SMTP)
    message['From'], message['To'] = account, ', '.join(to)
    if cc:
        message['Cc'] = ', '.join(cc)
    if bcc:
        message['Bcc'] = ', '.join(bcc)
    message['Subject'] = _header(args.get('subject', ''), 500)
    message['Message-ID'] = message_id
    message['Date'] = format_datetime(datetime.now(timezone.utc), usegmt=True)
    for field, key in (('In-Reply-To', 'in_reply_to'), ('References', 'references')):
        value = args.get(key)
        if value is not None:
            value = _header(value, 2000)
            if not value or any(not re.fullmatch(r'<[^<>@\s]+@[^<>@\s]+>', part) for part in value.split()):
                raise ValueError('invalid_thread_reference')
            message[field] = value
    message.set_content(body)
    return message, envelope


def make_mail_tool(*, conn: sqlite3.Connection, owner_user_id: int, account: str,
                   transport_id: str, transport_factory: Callable[[], Transport]) -> Tool:
    if type(owner_user_id) is not int or owner_user_id <= 0 or not ADDRESS.fullmatch(account):
        raise ValueError('invalid_trusted_mail_owner')
    if transport_id not in {'icloud-smtp', 'gmail-api'}:
        raise ValueError('unsupported_mail_transport')
    name = 'send_icloud_email' if transport_id == 'icloud-smtp' else 'send_gmail_email'
    trusted = {'_trusted_mail_account': account, '_trusted_mail_transport': transport_id}

    def handler(args: dict[str, Any]) -> dict[str, Any]:
        approval_id = args.get('_trusted_approval_id')
        payload = {key: value for key, value in args.items() if key != '_trusted_approval_id'}
        delivery_id, message_id = 'mail_' + uuid.uuid4().hex, '<' + uuid.uuid4().hex + '@' + account.split('@')[1] + '>'
        try:
            if type(approval_id) is not int or approval_id <= 0:
                raise ValueError('executor_claimed_approval_required')
            if set(payload) - PUBLIC - set(trusted) or any(payload.get(k) != v for k, v in trusted.items()):
                raise ValueError('mail_payload_or_account_mismatch')
            message, envelope = _prepare(payload, account, message_id)
            encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
            digest = hashlib.sha256(encoded.encode()).hexdigest()
            if conn.in_transaction:
                raise ValueError('delivery_requires_its_own_transaction')
            conn.execute('BEGIN IMMEDIATE')
            try:
                row = conn.execute('SELECT user_id,action_type,payload_json,status,decided_by_user_id,executed_at,expires_at FROM approvals WHERE id=?', (approval_id,)).fetchone()
                if row is None:
                    raise ValueError('approval_missing')
                owner, action, approved, status, decided_by, claimed_at, expires_at = tuple(row)
                if owner != owner_user_id or decided_by != owner_user_id or action != name or status != 'approved' or not claimed_at:
                    raise ValueError('approval_not_claimed_for_owner')
                if json.loads(approved) != payload:
                    raise ValueError('approval_payload_changed')
                expiry = datetime.fromisoformat(str(expires_at).replace('Z', '+00:00'))
                if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
                    raise ValueError('approval_expired')
                existing = conn.execute('SELECT delivery_id,payload_sha256,owner_user_id,transport,message_id,outcome FROM mail_deliveries WHERE approval_id=?', (approval_id,)).fetchone()
                if existing is not None:
                    did, previous_hash, previous_owner, previous_transport, mid, outcome = tuple(existing)
                    if (previous_hash, previous_owner, previous_transport) != (digest, owner_user_id, transport_id):
                        raise ValueError('delivery_binding_mismatch')
                    conn.rollback()
                    return dict(ok=False, executed=False, execution_attempted=False, delivery_id=did, message_id=mid, delivery_outcome=outcome, error='attempt_already_recorded', retry_allowed=False)
                conn.execute('INSERT INTO mail_deliveries(delivery_id,approval_id,owner_user_id,payload_sha256,transport,message_id,outcome,detail) VALUES(?,?,?,?,?,?,?,?)',
                             (delivery_id, approval_id, owner_user_id, digest, transport_id, message_id, 'ambiguous', json.dumps({'stage': 'reserved', 'reserved_at': _stamp()})))
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        except (ValueError, TypeError, sqlite3.Error, AttributeError):
            return dict(ok=False, executed=False, execution_attempted=False, error='mail_approval_or_ledger_gate_failed', retry_allowed=False)
        # The reservation survives transport failure, cancellation and host restart.
        # No automatic retries or new idempotency keys are generated.
        outcome, provider_id = 'ambiguous', ''
        try:
            result = transport_factory()(message, envelope)
            if isinstance(result, dict) and result.get('accepted') is True:
                outcome = 'sent'  # Legacy DB spelling: transport accepted, not delivered.
                provider_id = _header(result.get('provider_message_id', ''), 500)
        except (Exception, SystemExit):
            outcome = 'ambiguous'
        detail = json.dumps({'stage': 'transport_accepted' if outcome == 'sent' else 'needs_reconciliation',
                             'finished_at': _stamp(), 'provider_message_id': provider_id})
        try:
            cursor = conn.execute('UPDATE mail_deliveries SET outcome=?,detail=? WHERE delivery_id=? AND approval_id=? AND outcome=?', (outcome, detail, delivery_id, approval_id, 'ambiguous'))
            if cursor.rowcount != 1:
                raise sqlite3.IntegrityError('delivery_changed')
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            return dict(ok=False, executed=True, execution_attempted=True, delivery_id=delivery_id, error='delivery_ledger_unavailable', delivery_ambiguous=True, retry_allowed=False)
        return dict(ok=outcome == 'sent', executed=True, execution_attempted=True, delivery_ambiguous=outcome != 'sent', transport_accepted=outcome == 'sent', recipient_delivery_verified=False,
                    delivery_id=delivery_id, message_id=message_id, delivery_outcome=outcome, delivery_recorded=True, retry_allowed=False)

    address_list = {'type': 'array', 'maxItems': 10, 'items': {'type': 'string', 'maxLength': 254}}
    return Tool(name=name, description='Send bounded plain-text mail only through an exact owner approval claimed by Executor; preserve the authoritative delivery receipt. No attachment support or automatic retry.',
                parameters={'type': 'object', 'properties': {'to': address_list, 'cc': address_list, 'bcc': address_list,
                    'subject': {'type': 'string', 'maxLength': 500}, 'body': {'type': 'string', 'maxLength': 20000},
                    'in_reply_to': {'type': 'string'}, 'references': {'type': 'string'}, 'attachments': {'type': 'array', 'maxItems': 0}},
                    'required': ['to', 'subject', 'body'], 'additionalProperties': False},
                handler=handler, side_effect=True, trusted_payload=trusted,
                annotations={'readOnlyHint': False, 'destructiveHint': False, 'idempotentHint': False, 'openWorldHint': True})
