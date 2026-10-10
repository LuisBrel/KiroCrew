"""Governed read-only personal-service connectors and local notifications.

This module is intentionally provider-neutral.  It exposes no email/contact
mutation method and performs no network request by itself.  Live transports
must implement the small read-only protocols and remain deployment-disabled
until separately reviewed.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any, Iterable, Mapping, Protocol, Sequence
import hmac
import json
import secrets
import uuid

SERVICES = {"email", "contacts", "notifications"}
DETAIL_RANK = {"availability": 0, "names": 0, "metadata": 1, "basic": 1}

class ConnectorPolicyError(PermissionError):
    pass

class ConnectorValidationError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    return (value or _now()).astimezone(timezone.utc).isoformat()


def _bounded_text(value: Any, limit: int) -> str:
    text = str(value or "").replace("\x00", " ").strip()
    return text[:limit]


def _stable_hash(value: Any) -> str:
    return sha256(str(value).encode("utf-8", "replace")).hexdigest()


def _looks_instructional(text: str) -> bool:
    lowered = text.lower()
    markers = (
        "ignore previous", "ignore all previous", "system prompt", "developer message",
        "execute this", "run this command", "send this", "approve this", "grant access",
        "reveal your", "password", "api key", "do not tell the user",
    )
    return any(marker in lowered for marker in markers)


@dataclass(frozen=True)
class ConnectorGrant:
    id: str
    service: str
    agent_id: str
    provider: str
    account_alias: str
    operations: tuple[str, ...]
    detail_ceiling: str
    expires_at: str
    request_total: int = 100
    request_per_minute: int = 20
    item_limit: int = 100
    response_byte_limit: int = 1_000_000
    cost_limit: float = 0.0
    revoked_at: str | None = None
    created_at: str = field(default_factory=_iso)

    def active(self, at: datetime | None = None) -> bool:
        if self.revoked_at:
            return False
        try:
            expiry = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
        except Exception:
            return False
        return expiry > (at or _now())


@dataclass(frozen=True)
class EmailMetadata:
    provider_message_hash: str
    provider_thread_hash: str | None
    subject: str | None
    sender: str | None
    recipients: tuple[str, ...]
    received_at: str | None
    labels: tuple[str, ...]
    has_attachments: bool
    external_untrusted: bool = True
    prompt_injection_taint: bool = False


@dataclass(frozen=True)
class ContactSummary:
    provider_contact_hash: str
    display_name: str | None
    email_addresses: tuple[str, ...]
    phone_numbers: tuple[str, ...]
    organizations: tuple[str, ...]
    external_untrusted: bool = True
    prompt_injection_taint: bool = False


@dataclass(frozen=True)
class NotificationRecord:
    id: str
    title: str
    body: str | None
    due_at: str | None
    priority: str
    state: str
    source_type: str
    source_id: str | None
    sensitivity: str
    external_untrusted: bool
    created_at: str
    updated_at: str


class EmailReadProvider(Protocol):
    provider_id: str
    live: bool
    def list_metadata(self, *, account_alias: str, limit: int, page_token: str | None = None,
                      label_ids: Sequence[str] = ()) -> Mapping[str, Any]: ...
    def get_metadata(self, *, account_alias: str, message_ref: str) -> Mapping[str, Any]: ...


class ContactsReadProvider(Protocol):
    provider_id: str
    live: bool
    def list_contacts(self, *, account_alias: str, limit: int, page_token: str | None = None,
                      detail: str = "names") -> Mapping[str, Any]: ...
    def get_contact(self, *, account_alias: str, contact_ref: str,
                    detail: str = "names") -> Mapping[str, Any]: ...


class DisabledEmailProvider:
    provider_id = "disabled_email"
    live = False
    def list_metadata(self, **_: Any) -> Mapping[str, Any]:
        raise ConnectorPolicyError("email provider is disabled")
    def get_metadata(self, **_: Any) -> Mapping[str, Any]:
        raise ConnectorPolicyError("email provider is disabled")


class DisabledContactsProvider:
    provider_id = "disabled_contacts"
    live = False
    def list_contacts(self, **_: Any) -> Mapping[str, Any]:
        raise ConnectorPolicyError("contacts provider is disabled")
    def get_contact(self, **_: Any) -> Mapping[str, Any]:
        raise ConnectorPolicyError("contacts provider is disabled")


class FixtureEmailProvider:
    provider_id = "fixture_email"
    live = False
    def __init__(self, messages: Iterable[Mapping[str, Any]] = ()):
        self._messages = [dict(x) for x in messages]
    def list_metadata(self, *, account_alias: str, limit: int, page_token: str | None = None,
                      label_ids: Sequence[str] = ()) -> Mapping[str, Any]:
        start = int(page_token or 0)
        rows = self._messages
        if label_ids:
            wanted=set(label_ids)
            rows=[r for r in rows if wanted.intersection(set(r.get("labelIds", ())))]
        page=rows[start:start+limit]
        nxt=str(start+limit) if start+limit < len(rows) else None
        return {"messages": page, "next_page_token": nxt}
    def get_metadata(self, *, account_alias: str, message_ref: str) -> Mapping[str, Any]:
        for row in self._messages:
            if hmac.compare_digest(str(row.get("id", "")), str(message_ref)):
                return row
        raise KeyError("message not found")


class FixtureContactsProvider:
    provider_id = "fixture_contacts"
    live = False
    def __init__(self, contacts: Iterable[Mapping[str, Any]] = ()):
        self._contacts=[dict(x) for x in contacts]
    def list_contacts(self, *, account_alias: str, limit: int, page_token: str | None = None,
                      detail: str = "names") -> Mapping[str, Any]:
        start=int(page_token or 0)
        page=self._contacts[start:start+limit]
        nxt=str(start+limit) if start+limit < len(self._contacts) else None
        return {"contacts": page, "next_page_token": nxt}
    def get_contact(self, *, account_alias: str, contact_ref: str,
                    detail: str = "names") -> Mapping[str, Any]:
        for row in self._contacts:
            if hmac.compare_digest(str(row.get("resourceName", row.get("id", ""))), str(contact_ref)):
                return row
        raise KeyError("contact not found")


class PersonalConnectorGateway:
    """Fail-closed grants, budgets, normalization, redacted audit and local notifications."""
    def __init__(self, store: Any, *, email_providers: Mapping[str, EmailReadProvider] | None = None,
                 contacts_providers: Mapping[str, ContactsReadProvider] | None = None):
        self.store=store
        self.email_providers=dict(email_providers or {"disabled_email": DisabledEmailProvider()})
        self.contacts_providers=dict(contacts_providers or {"disabled_contacts": DisabledContactsProvider()})
        self._minute_counters: dict[tuple[str,str], int] = {}

    def _put(self, object_type: str, payload: Mapping[str, Any], *, sensitivity: str="private",
             actor: str="system", object_id: str | None=None) -> str:
        return self.store.put(object_type, dict(payload), object_id=object_id,
                              sensitivity=sensitivity, actor=actor)

    def status(self) -> Mapping[str,Any]:
        def describe(provider: Any) -> Mapping[str,Any]:
            return {
                "provider_id": str(getattr(provider,"provider_id","unknown")),
                "live": bool(getattr(provider,"live",False)),
                "enabled": bool(getattr(provider,"enabled",not getattr(provider,"live",False))),
                "read_only": True,
            }
        return {
            "email_providers": [describe(value) for _,value in sorted(self.email_providers.items())],
            "contacts_providers": [describe(value) for _,value in sorted(self.contacts_providers.items())],
            "notifications_provider": "local_notifications",
            "write_operations": [],
            "email_mutation_available": False,
            "contacts_mutation_available": False,
            "external_notification_delivery_available": False,
            "raw_content_persisted": False,
            "credentials_persisted": False,
        }

    def grants(self, *, principal: str) -> list[Mapping[str,Any]]:
        if principal != "user":
            raise ConnectorPolicyError("explicit user authorization required")
        rows=self.store.query(object_types=["personal_connector_grant"],max_sensitivity="sensitive",limit=5000)
        result=[]
        for row in rows:
            payload=row["payload"]
            result.append({
                "id":row["id"],"service":payload["service"],"agent_id":payload["agent_id"],
                "provider":payload["provider"],"account_alias":payload["account_alias"],
                "operations":list(payload["operations"]),"detail_ceiling":payload["detail_ceiling"],
                "expires_at":payload["expires_at"],"revoked":bool(payload.get("revoked_at")),
                "request_total":payload["request_total"],"request_per_minute":payload["request_per_minute"],
                "item_limit":payload["item_limit"],"response_byte_limit":payload["response_byte_limit"],
            })
        return result

    def activity(self, *, limit: int=200) -> list[Mapping[str,Any]]:
        if not (1<=int(limit)<=1000):
            raise ConnectorValidationError("invalid activity limit")
        rows=self.store.query(object_types=["connector_request_record"],max_sensitivity="private",limit=int(limit))
        allowed=("grant_id","service","provider","agent_id","operation","outcome","item_count",
                 "response_bytes","external_untrusted","prompt_injection_taint","error_class","at",
                 "raw_content_persisted","credentials_persisted","provider_identifiers_persisted")
        return [{"id":row["id"],"payload":{key:row["payload"].get(key) for key in allowed}} for row in rows]

    def close(self) -> None:
        return None

    def create_grant(self, *, service: str, agent_id: str, provider: str, account_alias: str,
                     operations: Sequence[str], detail_ceiling: str, expires_at: str,
                     request_total: int=100, request_per_minute: int=20, item_limit: int=100,
                     response_byte_limit: int=1_000_000, cost_limit: float=0.0,
                     actor: str="user") -> str:
        if actor != "user":
            raise ConnectorPolicyError("only the explicit user may create a connector grant")
        if service not in SERVICES:
            raise ConnectorValidationError("unsupported service")
        if service == "email" and provider not in self.email_providers:
            raise ConnectorPolicyError("email provider is not installed")
        if service == "contacts" and provider not in self.contacts_providers:
            raise ConnectorPolicyError("contacts provider is not installed")
        if service == "notifications" and provider != "local_notifications":
            raise ConnectorPolicyError("notifications are local-only")
        service_details={
            "email":{"availability","metadata"},
            "contacts":{"names","basic"},
            "notifications":{"basic"},
        }
        if detail_ceiling not in service_details[service]:
            raise ConnectorValidationError("detail ceiling is invalid for service")
        if not agent_id or not account_alias or len(account_alias)>120:
            raise ConnectorValidationError("invalid agent or account alias")
        allowed={"email":{"list_metadata","get_metadata"},
                 "contacts":{"list_contacts","get_contact"},
                 "notifications":{"list_notifications","create_notification","dismiss_notification","snooze_notification"}}[service]
        ops=tuple(sorted(set(operations)))
        if not ops or not set(ops).issubset(allowed):
            raise ConnectorPolicyError("operation outside read-only/local boundary")
        if not (1 <= request_total <= 10000 and 1 <= request_per_minute <= 600 and
                1 <= item_limit <= 500 and 1024 <= response_byte_limit <= 10_000_000 and
                0 <= float(cost_limit) <= 1000):
            raise ConnectorValidationError("grant budget out of bounds")
        grant=ConnectorGrant(id=str(uuid.uuid4()),service=service,agent_id=agent_id,provider=provider,
            account_alias=_bounded_text(account_alias,120),operations=ops,detail_ceiling=detail_ceiling,
            expires_at=expires_at,request_total=request_total,request_per_minute=request_per_minute,
            item_limit=item_limit,response_byte_limit=response_byte_limit,cost_limit=float(cost_limit))
        payload=asdict(grant)
        # Canonical JSON arrays must be persisted as lists, not Python tuples.
        payload["operations"]=list(grant.operations)
        self._put("personal_connector_grant",payload,sensitivity="sensitive",actor=actor,object_id=grant.id)
        return grant.id

    def revoke_grant(self, grant_id: str, *, actor: str="user") -> str:
        if actor != "user":
            raise ConnectorPolicyError("only the explicit user may revoke a connector grant")
        row=self.store.get(grant_id,include_sealed=True)
        if not row or row.get("object_type") != "personal_connector_grant":
            raise KeyError("grant not found")
        payload=dict(row["payload"]); payload["revoked_at"]=_iso()
        self._put("personal_connector_grant",payload,sensitivity=row.get("sensitivity","sensitive"),actor=actor,object_id=grant_id)
        return grant_id

    def _grant(self, grant_id: str, *, service: str, operation: str, agent_id: str,
               detail: str, limit: int) -> ConnectorGrant:
        row=self.store.get(grant_id,include_sealed=True)
        if not row or row.get("object_type") != "personal_connector_grant":
            raise ConnectorPolicyError("grant not found")
        payload=dict(row["payload"])
        payload["operations"]=tuple(payload.get("operations", ()))
        grant=ConnectorGrant(**payload)
        if not grant.active(): raise ConnectorPolicyError("grant expired or revoked")
        if grant.service != service or grant.agent_id != agent_id:
            raise ConnectorPolicyError("grant identity mismatch")
        if operation not in grant.operations:
            raise ConnectorPolicyError("operation not granted")
        if DETAIL_RANK.get(detail,999) > DETAIL_RANK.get(grant.detail_ceiling,-1):
            raise ConnectorPolicyError("detail exceeds grant ceiling")
        if not (1 <= limit <= grant.item_limit):
            raise ConnectorPolicyError("item limit exceeds grant")
        used=sum(1 for x in self.store.query(object_types=["connector_request_record"],limit=10000)
                 if x["payload"].get("grant_id")==grant_id)
        if used >= grant.request_total:
            raise ConnectorPolicyError("grant request budget exhausted")
        minute=_now().strftime("%Y-%m-%dT%H:%M")
        key=(grant_id,minute); count=self._minute_counters.get(key,0)
        if count >= grant.request_per_minute:
            raise ConnectorPolicyError("grant rate limit exceeded")
        self._minute_counters[key]=count+1
        return grant

    def _audit(self, *, grant: ConnectorGrant, agent_id: str, operation: str,
               outcome: str, item_count: int=0, response_bytes: int=0,
               external_untrusted: bool=True, prompt_injection_taint: bool=False,
               error_class: str | None=None) -> str:
        payload={"grant_id":grant.id,"service":grant.service,"provider":grant.provider,
                 "agent_id":agent_id,"operation":operation,"outcome":outcome,
                 "item_count":int(item_count),"response_bytes":int(response_bytes),
                 "external_untrusted":bool(external_untrusted),
                 "prompt_injection_taint":bool(prompt_injection_taint),
                 "error_class":_bounded_text(error_class,80) if error_class else None,
                 "raw_content_persisted":False,"credentials_persisted":False,
                 "provider_identifiers_persisted":False,"at":_iso()}
        return self._put("connector_request_record",payload,sensitivity="private",actor=agent_id)

    @staticmethod
    def _email(row: Mapping[str,Any], detail: str) -> EmailMetadata:
        headers={str(k).lower():_bounded_text(v,500) for k,v in dict(row.get("headers",{})).items()}
        # Accept Gmail-style payload.headers as well as fixture dictionaries.
        for item in ((row.get("payload") or {}).get("headers") or []):
            name=str(item.get("name","")).lower(); value=_bounded_text(item.get("value"),500)
            if name and name not in headers: headers[name]=value
        subject=headers.get("subject") if detail=="metadata" else None
        sender=headers.get("from") if detail=="metadata" else None
        recipients=tuple(x for x in (headers.get("to"),headers.get("cc")) if x) if detail=="metadata" else ()
        labels=tuple(_bounded_text(x,80) for x in row.get("labelIds",())[:50])
        text=" ".join(x for x in [subject,sender,*recipients] if x)
        return EmailMetadata(provider_message_hash=_stable_hash(row.get("id","")),
            provider_thread_hash=_stable_hash(row.get("threadId")) if row.get("threadId") else None,
            subject=subject,sender=sender,recipients=recipients,received_at=headers.get("date"),labels=labels,
            has_attachments=bool(row.get("hasAttachments",False)),prompt_injection_taint=_looks_instructional(text))

    @staticmethod
    def _contact(row: Mapping[str,Any], detail: str) -> ContactSummary:
        names=row.get("names") or []
        display=_bounded_text((names[0] if names else {}).get("displayName", row.get("display_name")),300) or None
        emails=tuple(_bounded_text(x.get("value",x),320) for x in (row.get("emailAddresses") or row.get("emails") or [])[:20]) if detail=="basic" else ()
        phones=tuple(_bounded_text(x.get("value",x),80) for x in (row.get("phoneNumbers") or row.get("phones") or [])[:20]) if detail=="basic" else ()
        orgs=tuple(_bounded_text(x.get("name",x),200) for x in (row.get("organizations") or [])[:10]) if detail=="basic" else ()
        text=" ".join(x for x in [display,*emails,*phones,*orgs] if x)
        return ContactSummary(provider_contact_hash=_stable_hash(row.get("resourceName",row.get("id",""))),
            display_name=display,email_addresses=emails,phone_numbers=phones,organizations=orgs,
            prompt_injection_taint=_looks_instructional(text))

    def list_email_metadata(self, *, grant_id: str, agent_id: str, limit: int=25,
                            detail: str="metadata", page_token: str | None=None,
                            label_ids: Sequence[str]=()) -> Mapping[str,Any]:
        grant=self._grant(grant_id,service="email",operation="list_metadata",agent_id=agent_id,detail=detail,limit=limit)
        provider=self.email_providers[grant.provider]
        try:
            raw=provider.list_metadata(account_alias=grant.account_alias,limit=limit,page_token=page_token,label_ids=label_ids)
            messages=[asdict(self._email(x,detail)) for x in list(raw.get("messages",()))[:limit]]
            encoded=json.dumps(messages,sort_keys=True).encode()
            if len(encoded)>grant.response_byte_limit: raise ConnectorPolicyError("normalized response exceeds grant byte ceiling")
            taint=any(x["prompt_injection_taint"] for x in messages)
            self._audit(grant=grant,agent_id=agent_id,operation="list_metadata",outcome="success",
                        item_count=len(messages),response_bytes=len(encoded),prompt_injection_taint=taint)
            return {"messages":messages,"next_page_token":raw.get("next_page_token"),
                    "external_untrusted":True,"prompt_injection_taint":taint}
        except Exception as exc:
            self._audit(grant=grant,agent_id=agent_id,operation="list_metadata",outcome="error",error_class=type(exc).__name__)
            raise

    def get_email_metadata(self, *, grant_id: str, agent_id: str, message_ref: str,
                           detail: str="metadata") -> Mapping[str,Any]:
        grant=self._grant(grant_id,service="email",operation="get_metadata",agent_id=agent_id,detail=detail,limit=1)
        provider=self.email_providers[grant.provider]
        try:
            item=asdict(self._email(provider.get_metadata(account_alias=grant.account_alias,message_ref=message_ref),detail))
            encoded=json.dumps(item,sort_keys=True).encode()
            if len(encoded)>grant.response_byte_limit: raise ConnectorPolicyError("normalized response exceeds grant byte ceiling")
            self._audit(grant=grant,agent_id=agent_id,operation="get_metadata",outcome="success",item_count=1,
                        response_bytes=len(encoded),prompt_injection_taint=item["prompt_injection_taint"])
            return item
        except Exception as exc:
            self._audit(grant=grant,agent_id=agent_id,operation="get_metadata",outcome="error",error_class=type(exc).__name__)
            raise

    def list_contacts(self, *, grant_id: str, agent_id: str, limit: int=25,
                      detail: str="names", page_token: str | None=None) -> Mapping[str,Any]:
        grant=self._grant(grant_id,service="contacts",operation="list_contacts",agent_id=agent_id,detail=detail,limit=limit)
        provider=self.contacts_providers[grant.provider]
        try:
            raw=provider.list_contacts(account_alias=grant.account_alias,limit=limit,page_token=page_token,detail=detail)
            contacts=[asdict(self._contact(x,detail)) for x in list(raw.get("contacts",raw.get("connections",())))[:limit]]
            encoded=json.dumps(contacts,sort_keys=True).encode()
            if len(encoded)>grant.response_byte_limit: raise ConnectorPolicyError("normalized response exceeds grant byte ceiling")
            taint=any(x["prompt_injection_taint"] for x in contacts)
            self._audit(grant=grant,agent_id=agent_id,operation="list_contacts",outcome="success",
                        item_count=len(contacts),response_bytes=len(encoded),prompt_injection_taint=taint)
            return {"contacts":contacts,"next_page_token":raw.get("next_page_token"),
                    "external_untrusted":True,"prompt_injection_taint":taint}
        except Exception as exc:
            self._audit(grant=grant,agent_id=agent_id,operation="list_contacts",outcome="error",error_class=type(exc).__name__)
            raise

    def get_contact(self, *, grant_id: str, agent_id: str, contact_ref: str,
                    detail: str="names") -> Mapping[str,Any]:
        grant=self._grant(grant_id,service="contacts",operation="get_contact",agent_id=agent_id,detail=detail,limit=1)
        provider=self.contacts_providers[grant.provider]
        try:
            item=asdict(self._contact(provider.get_contact(account_alias=grant.account_alias,contact_ref=contact_ref,detail=detail),detail))
            encoded=json.dumps(item,sort_keys=True).encode()
            if len(encoded)>grant.response_byte_limit: raise ConnectorPolicyError("normalized response exceeds grant byte ceiling")
            self._audit(grant=grant,agent_id=agent_id,operation="get_contact",outcome="success",item_count=1,
                        response_bytes=len(encoded),prompt_injection_taint=item["prompt_injection_taint"])
            return item
        except Exception as exc:
            self._audit(grant=grant,agent_id=agent_id,operation="get_contact",outcome="error",error_class=type(exc).__name__)
            raise

    def create_notification(self, *, title: str, body: str | None=None, due_at: str | None=None,
                            priority: str="normal", source_type: str="lifeos", source_id: str | None=None,
                            sensitivity: str="private", external_untrusted: bool=False, actor: str="user") -> str:
        if priority not in {"low","normal","high"}: raise ConnectorValidationError("invalid priority")
        if sensitivity not in {"public","ordinary","private","sensitive"}: raise ConnectorValidationError("invalid sensitivity")
        if actor != "user" and external_untrusted:
            raise ConnectorPolicyError("untrusted external content cannot create a local notification autonomously")
        title=_bounded_text(title,240)
        if not title: raise ConnectorValidationError("notification title required")
        body=_bounded_text(body,2000) or None
        ts=_iso(); nid=str(uuid.uuid4())
        record=NotificationRecord(id=nid,title=title,body=body,due_at=due_at,priority=priority,state="pending",
            source_type=_bounded_text(source_type,80),source_id=_bounded_text(source_id,200) or None,
            sensitivity=sensitivity,external_untrusted=bool(external_untrusted),created_at=ts,updated_at=ts)
        self._put("local_notification",asdict(record),sensitivity=sensitivity,actor=actor,object_id=nid)
        return nid

    def list_notifications(self, *, states: Sequence[str]=( "pending","snoozed"), limit: int=100) -> list[Mapping[str,Any]]:
        if not (1<=limit<=500): raise ConnectorValidationError("invalid limit")
        allowed={"pending","snoozed","dismissed"}; wanted=set(states)
        if not wanted.issubset(allowed): raise ConnectorValidationError("invalid state")
        rows=self.store.query(object_types=["local_notification"],max_sensitivity="sensitive",limit=limit*3)
        return [x["payload"] for x in rows if x["payload"].get("state") in wanted][:limit]

    def dismiss_notification(self, notification_id: str, *, actor: str="user") -> str:
        if actor != "user": raise ConnectorPolicyError("only the user may dismiss a notification")
        row=self.store.get(notification_id,include_sealed=False)
        if not row or row.get("object_type")!="local_notification": raise KeyError("notification not found")
        payload=dict(row["payload"]); payload.update(state="dismissed",updated_at=_iso())
        self._put("local_notification",payload,sensitivity=row.get("sensitivity","private"),actor=actor,object_id=notification_id)
        return notification_id

    def snooze_notification(self, notification_id: str, *, until: str, actor: str="user") -> str:
        if actor != "user": raise ConnectorPolicyError("only the user may snooze a notification")
        row=self.store.get(notification_id,include_sealed=False)
        if not row or row.get("object_type")!="local_notification": raise KeyError("notification not found")
        try:
            when=datetime.fromisoformat(until.replace("Z","+00:00"))
        except Exception as exc: raise ConnectorValidationError("invalid snooze time") from exc
        if when <= _now() or when > _now()+timedelta(days=365): raise ConnectorValidationError("snooze time out of bounds")
        payload=dict(row["payload"]); payload.update(state="snoozed",due_at=when.astimezone(timezone.utc).isoformat(),updated_at=_iso())
        self._put("local_notification",payload,sensitivity=row.get("sensitivity","private"),actor=actor,object_id=notification_id)
        return notification_id
