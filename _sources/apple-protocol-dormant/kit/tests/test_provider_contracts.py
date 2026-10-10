from __future__ import annotations
import json
from pathlib import Path
import pytest
from apple_agents_core.errors import AgentSystemError, PolicyViolationError
from apple_agents_core.providers import AgentRequest, OpenAIProvider, CodexCLIProvider, ProcessAgentProvider, parse_codex_jsonl


def stream(*events):
    return '\n'.join(json.dumps(event) for event in events)


@pytest.mark.parametrize('provider',[OpenAIProvider(),CodexCLIProvider(),ProcessAgentProvider({'engineer':['a-command']})])
def test_direct_adapter_cannot_bypass_disabled_live_engine(tmp_path,provider):
    with pytest.raises(AgentSystemError):
        provider.execute(AgentRequest(task_id='AA-001',role='engineer',prompt='Implement',workspace=tmp_path,allowed_paths=['owned/**']))
    assert list(tmp_path.iterdir())==[]


def test_complete_codex_events_are_parsed_as_jsonl():
    result=parse_codex_jsonl(stream({'type':'thread.started','thread_id':'t'},{'type':'item.completed','item':{'type':'agent_message','text':'Inspection complete'}},{'type':'turn.completed','usage':{'input_tokens':10,'output_tokens':3}}))
    assert result['text']=='Inspection complete'
    assert result['usage']['input_tokens']==10
    assert result['events_observed']==3
    assert result['scope']=='recorded_events_not_test_evidence'


@pytest.mark.parametrize('text',['not json','{}','[]','',stream({'type':'turn.failed'}),stream({'type':'item.completed','item':[]}),stream({'type':'turn.completed','usage':'bad'}),stream({'type':'turn.completed'},{'type':'turn.completed'}),stream({'type':'turn.completed'},{'type':'item.completed'})])
def test_malformed_failed_and_incomplete_streams_never_pass(text):
    with pytest.raises(PolicyViolationError): parse_codex_jsonl(text)


def test_output_limit_is_explicit():
    with pytest.raises(PolicyViolationError,match='size limit'):
        parse_codex_jsonl(stream({'type':'turn.completed'}),maximum_bytes=2)
