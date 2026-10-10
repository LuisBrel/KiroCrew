from __future__ import annotations

import io
import json
import socket
from pathlib import Path

import pytest

from runtime.app import RuntimeConfigurationError, build_runtime
from runtime.https_research import (
    HTTPSReadOnlyBackend,
    parse_https_response,
    resolve_public_addresses,
    validate_resolved_addresses,
)
from runtime.research import (
    BackendResearchResponse,
    ResearchBackend,
    ResearchBudgetExceeded,
    ResearchPolicyError,
)

ROOT=Path(__file__).resolve().parents[1]
URL="https://example.org/science/control"


def answer(ip):
    family=socket.AF_INET6 if ":" in ip else socket.AF_INET
    sockaddr=(ip,443,0,0) if family==socket.AF_INET6 else (ip,443)
    return (family,socket.SOCK_STREAM,socket.IPPROTO_TCP,"",sockaddr)


def response(headers="Content-Type: text/plain\r\nContent-Length: 5\r\n",body=b"hello",status="200 OK"):
    return io.BytesIO((f"HTTP/1.1 {status}\r\n{headers}\r\n").encode("ascii")+body)


def test_public_address_validation_rejects_local_reserved_and_mixed_answers():
    assert validate_resolved_addresses(["8.8.8.8"]) == ("8.8.8.8",)
    for values in [
        ["127.0.0.1"], ["10.0.0.1"], ["169.254.169.254"], ["::1"],
        ["8.8.8.8","10.0.0.1"], ["192.0.2.10"],
    ]:
        with pytest.raises(ResearchPolicyError):
            validate_resolved_addresses(values)


def test_dns_is_resolved_once_and_numeric_address_is_pinned():
    calls=[]
    def resolver(host,port,**kwargs):
        calls.append((host,port,kwargs)); return [answer("8.8.8.8")]
    class CapturingBackend(HTTPSReadOnlyBackend):
        def _fetch_pinned(self, *, host, address, target, max_bytes):
            self.captured=(host,address,target,max_bytes)
            return b"pinned body","text/plain",200
    backend=CapturingBackend(resolver=resolver)
    result=backend.fetch(URL,max_bytes=1024)
    assert calls and len(calls)==1
    assert backend.captured==("example.org","8.8.8.8","/science/control",1024)
    assert result.content==b"pinned body"
    assert result.final_url==URL


def test_private_dns_answer_stops_before_transport():
    class NeverTransport(HTTPSReadOnlyBackend):
        def _fetch_pinned(self, **kwargs):
            raise AssertionError("transport must not run")
    backend=NeverTransport(resolver=lambda *a,**k:[answer("127.0.0.1")])
    with pytest.raises(ResearchPolicyError):
        backend.fetch(URL,max_bytes=1024)


def test_http_parser_accepts_bounded_fixed_and_chunked_text():
    body,media,status=parse_https_response(response(),max_bytes=100)
    assert (body,media,status)==(b"hello","text/plain",200)
    chunked=io.BytesIO(
        b"HTTP/1.1 200 OK\r\nContent-Type: application/json; charset=utf-8\r\n"
        b"Transfer-Encoding: chunked\r\n\r\n4\r\n{\"x\"\r\n3\r\n:1}\r\n0\r\n\r\n"
    )
    body,media,status=parse_https_response(chunked,max_bytes=100)
    assert body==b'{"x":1}' and media=="application/json" and status==200


@pytest.mark.parametrize("stream,error",[
    (response(status="302 Found",headers="Location: https://example.org/other\r\nContent-Length: 0\r\n",body=b""),ResearchPolicyError),
    (response(headers="Content-Type: text/plain\r\nContent-Encoding: gzip\r\nContent-Length: 5\r\n"),ResearchPolicyError),
    (response(headers="Content-Type: image/png\r\nContent-Length: 5\r\n"),ResearchPolicyError),
    (response(headers="Content-Type: text/plain\r\nContent-Length: 999\r\n",body=b""),ResearchBudgetExceeded),
])
def test_http_parser_rejects_redirect_compression_media_and_oversize(stream,error):
    with pytest.raises(error):
        parse_https_response(stream,max_bytes=100)


def test_http_parser_rejects_excessive_headers_and_chunk_body():
    headers="".join(f"X-{i}: value\r\n" for i in range(70))+"Content-Type: text/plain\r\n"
    with pytest.raises(ResearchBudgetExceeded):
        parse_https_response(response(headers=headers,body=b""),max_bytes=100)
    stream=io.BytesIO(
        b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nTransfer-Encoding: chunked\r\n\r\n"
        b"65\r\n"+b"a"*101+b"\r\n0\r\n\r\n"
    )
    with pytest.raises(ResearchBudgetExceeded):
        parse_https_response(stream,max_bytes=100)


class FakeLiveBackend(ResearchBackend):
    def fetch(self, canonical_url, *, max_bytes):
        return BackendResearchResponse(
            "verified fixture over reviewed live boundary",media_type="text/plain",
            final_url=canonical_url,trust_class="untrusted",status_code=200,
        )


def test_live_provider_is_disabled_by_default_and_requires_two_explicit_switches(tmp_path):
    runtime=build_runtime(ROOT,tmp_path/"default.db")
    try:
        provider=next(x for x in runtime.services.research_status()["providers"] if x["provider_id"]=="https_readonly")
        assert provider["status"]=="disabled"
        assert provider["network_access"] is False
        assert runtime.services.research_status()["live_network_enabled"] is False
    finally: runtime.close()
    with pytest.raises(ResearchPolicyError):
        build_runtime(
            ROOT,tmp_path/"denied.db",research_backends={"https_readonly":FakeLiveBackend()},
            enabled_research_providers=["https_readonly"],
        )
    with pytest.raises(RuntimeConfigurationError, match="encrypted"):
        build_runtime(
            ROOT,tmp_path/"plaintext-live.db",
            allow_live_research_network=True,
            enabled_research_providers=["https_readonly"],
        )


def test_explicitly_enabled_live_provider_still_requires_agent_grant_and_domain_allowlist(tmp_path):
    runtime=build_runtime(
        ROOT,tmp_path/"enabled.db",storage_backend="encrypted_memory",
        passphrase="test-only-live-research-passphrase",
        research_backends={"https_readonly":FakeLiveBackend()},
        allow_live_research_network=True,enabled_research_providers=["https_readonly"],
    )
    try:
        status=runtime.services.research_status()
        provider=next(x for x in status["providers"] if x["provider_id"]=="https_readonly")
        assert provider["status"]=="configured" and provider["network_access"] is True
        assert status["live_network_enabled"] is True
        grant=runtime.services.create_research_grant(
            "deep_researcher",["https_readonly"],["example.org"],principal="user",
        )
        result=runtime.services.fetch_research_document(
            URL,grant,actor="deep_researcher",provider_id="https_readonly",
        )
        assert result["document"]["tainted"] is True
        assert result["document"]["provider_id"]=="https_readonly"
        assert result["document"]["trust_class"]=="untrusted"
        assert runtime.store.get(result["fetch_record_id"])["payload"]["raw_content_persisted"] is False
    finally: runtime.close()


def test_live_scholarly_activation_requires_matching_research_provider(tmp_path):
    with pytest.raises(RuntimeConfigurationError, match="matching research provider"):
        build_runtime(
            ROOT, tmp_path / "missing-research.db",
            storage_backend="encrypted_memory",
            passphrase="test-only-scholarly-passphrase",
            allow_live_research_network=True,
            enabled_scholarly_providers=["arxiv_api"],
        )
    with pytest.raises(RuntimeConfigurationError, match="encrypted"):
        build_runtime(
            ROOT, tmp_path / "plaintext-scholarly.db",
            allow_live_research_network=True,
            enabled_research_providers=["https_readonly"],
            enabled_scholarly_providers=["arxiv_api"],
        )
