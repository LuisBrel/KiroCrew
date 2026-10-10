"""Reviewed, disabled-by-default read-only Google personal-service transports.

Only fixed Google API hosts and fixed GET methods are supported.  Credentials
are resolved externally for each call and are never retained by the provider.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence
import http.client
import ipaddress
import json
import re
import socket
import ssl
from urllib.parse import urlencode, quote

from .personal_services import ConnectorPolicyError, ConnectorValidationError

GMAIL_HOST="gmail.googleapis.com"
PEOPLE_HOST="people.googleapis.com"
_ID=re.compile(r"^[A-Za-z0-9_-]{1,256}$")
_PERSON=re.compile(r"^people/[A-Za-z0-9_-]{1,256}$")

class GoogleTransportError(RuntimeError): pass


def _public_addresses(host: str) -> list[str]:
    infos=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    addrs=sorted({item[4][0] for item in infos})
    if not addrs: raise GoogleTransportError("DNS returned no addresses")
    for value in addrs:
        ip=ipaddress.ip_address(value)
        if not ip.is_global:
            raise GoogleTransportError("Google API hostname resolved to a non-public address")
    return addrs


class StrictGoogleJSONClient:
    """Single-request fixed-host JSON client with public-DNS and TLS checks."""
    def __init__(self, *, timeout_seconds: float=15.0, max_response_bytes: int=2_000_000):
        if not (1 <= timeout_seconds <= 60): raise ConnectorValidationError("invalid timeout")
        if not (1024 <= max_response_bytes <= 10_000_000): raise ConnectorValidationError("invalid byte limit")
        self.timeout_seconds=float(timeout_seconds); self.max_response_bytes=int(max_response_bytes)

    def get_json(self, *, host: str, target: str, bearer_token: str) -> Mapping[str,Any]:
        if host not in {GMAIL_HOST,PEOPLE_HOST}: raise ConnectorPolicyError("host is not allow-listed")
        if not target.startswith("/") or "\r" in target or "\n" in target or len(target)>4096:
            raise ConnectorValidationError("invalid request target")
        token=str(bearer_token or "")
        if not token or any(ch in token for ch in "\r\n") or len(token)>8192:
            raise ConnectorPolicyError("credential resolver returned an invalid token")
        addresses=_public_addresses(host)
        last=None
        for address in addresses:
            raw=None; tls=None
            try:
                raw=socket.create_connection((address,443),timeout=self.timeout_seconds)
                ctx=ssl.create_default_context(); ctx.minimum_version=ssl.TLSVersion.TLSv1_2
                tls=ctx.wrap_socket(raw,server_hostname=host)
                request=(f"GET {target} HTTP/1.1\r\nHost: {host}\r\n"
                         f"Authorization: Bearer {token}\r\nAccept: application/json\r\n"
                         "Accept-Encoding: identity\r\nConnection: close\r\nUser-Agent: LifeOS-LuisB/readonly\r\n\r\n")
                tls.sendall(request.encode("ascii"))
                response=http.client.HTTPResponse(tls); response.begin()
                if response.status != 200:
                    raise GoogleTransportError(f"provider returned HTTP {response.status}")
                if response.getheader("Content-Encoding") not in (None,"identity"):
                    raise GoogleTransportError("compressed provider response rejected")
                ctype=(response.getheader("Content-Type") or "").split(";",1)[0].strip().lower()
                if ctype not in {"application/json","application/problem+json"}:
                    raise GoogleTransportError("unexpected response media type")
                length=response.getheader("Content-Length")
                if length:
                    try: declared=int(length)
                    except ValueError as exc: raise GoogleTransportError("invalid Content-Length") from exc
                    if declared<0 or declared>self.max_response_bytes:
                        raise GoogleTransportError("provider response exceeds byte ceiling")
                data=response.read(self.max_response_bytes+1)
                if len(data)>self.max_response_bytes: raise GoogleTransportError("provider response exceeds byte ceiling")
                try: value=json.loads(data.decode("utf-8"))
                except Exception as exc: raise GoogleTransportError("invalid JSON response") from exc
                if not isinstance(value,dict): raise GoogleTransportError("provider JSON must be an object")
                return value
            except Exception as exc:
                last=exc
            finally:
                try:
                    if tls: tls.close()
                    elif raw: raw.close()
                except Exception: pass
        if isinstance(last,GoogleTransportError): raise last
        raise GoogleTransportError("unable to reach reviewed provider") from last


@dataclass
class GoogleGmailMetadataProvider:
    token_resolver: Callable[[],str]
    client: Any
    enabled: bool=False
    provider_id: str="google_gmail_metadata"
    live: bool=True
    max_list: int=100

    def _enabled(self):
        if not self.enabled: raise ConnectorPolicyError("live Gmail provider is deployment-disabled")
    def _token(self)->str:
        token=self.token_resolver()
        if not token: raise ConnectorPolicyError("Gmail credential unavailable")
        return token
    def list_metadata(self, *, account_alias: str, limit: int, page_token: str|None=None,
                      label_ids: Sequence[str]=()) -> Mapping[str,Any]:
        self._enabled()
        if not (1<=limit<=self.max_list): raise ConnectorValidationError("Gmail list limit out of bounds")
        params=[("maxResults",str(limit))]
        if page_token:
            if len(page_token)>1000: raise ConnectorValidationError("page token too long")
            params.append(("pageToken",page_token))
        for label in label_ids[:20]:
            if not _ID.fullmatch(str(label)): raise ConnectorValidationError("invalid label identifier")
            params.append(("labelIds",str(label)))
        token=self._token()
        listing=self.client.get_json(host=GMAIL_HOST,target="/gmail/v1/users/me/messages?"+urlencode(params),bearer_token=token)
        messages=[]
        for ref in list(listing.get("messages",()))[:limit]:
            mid=str(ref.get("id", ""))
            if not _ID.fullmatch(mid): raise GoogleTransportError("provider returned invalid message identifier")
            params2=[("format","metadata")]
            for header in ("Subject","From","To","Cc","Date"):
                params2.append(("metadataHeaders",header))
            item=self.client.get_json(host=GMAIL_HOST,target=f"/gmail/v1/users/me/messages/{quote(mid,safe='')}?"+urlencode(params2),bearer_token=token)
            messages.append(item)
        return {"messages":messages,"next_page_token":listing.get("nextPageToken")}
    def get_metadata(self, *, account_alias: str, message_ref: str) -> Mapping[str,Any]:
        self._enabled()
        if not _ID.fullmatch(str(message_ref)): raise ConnectorValidationError("invalid message reference")
        params=[("format","metadata")]+[("metadataHeaders",h) for h in ("Subject","From","To","Cc","Date")]
        return self.client.get_json(host=GMAIL_HOST,target=f"/gmail/v1/users/me/messages/{quote(str(message_ref),safe='')}?"+urlencode(params),bearer_token=self._token())


@dataclass
class GooglePeopleReadOnlyProvider:
    token_resolver: Callable[[],str]
    client: Any
    enabled: bool=False
    provider_id: str="google_people_readonly"
    live: bool=True
    max_list: int=100

    def _enabled(self):
        if not self.enabled: raise ConnectorPolicyError("live Google People provider is deployment-disabled")
    def _token(self)->str:
        token=self.token_resolver()
        if not token: raise ConnectorPolicyError("Contacts credential unavailable")
        return token
    @staticmethod
    def _fields(detail: str)->str:
        if detail=="names": return "names"
        if detail=="basic": return "names,emailAddresses,phoneNumbers,organizations"
        raise ConnectorValidationError("invalid contacts detail")
    def list_contacts(self, *, account_alias: str, limit: int, page_token: str|None=None,
                      detail: str="names") -> Mapping[str,Any]:
        self._enabled()
        if not (1<=limit<=self.max_list): raise ConnectorValidationError("contacts list limit out of bounds")
        params=[("pageSize",str(limit)),("personFields",self._fields(detail)),("sortOrder","LAST_MODIFIED_DESCENDING")]
        if page_token:
            if len(page_token)>1000: raise ConnectorValidationError("page token too long")
            params.append(("pageToken",page_token))
        out=self.client.get_json(host=PEOPLE_HOST,target="/v1/people/me/connections?"+urlencode(params),bearer_token=self._token())
        return {"contacts":list(out.get("connections",()))[:limit],"next_page_token":out.get("nextPageToken")}
    def get_contact(self, *, account_alias: str, contact_ref: str, detail: str="names") -> Mapping[str,Any]:
        self._enabled()
        if not _PERSON.fullmatch(str(contact_ref)): raise ConnectorValidationError("invalid contact reference")
        target=f"/v1/{quote(str(contact_ref),safe='/')}?"+urlencode({"personFields":self._fields(detail)})
        return self.client.get_json(host=PEOPLE_HOST,target=target,bearer_token=self._token())
