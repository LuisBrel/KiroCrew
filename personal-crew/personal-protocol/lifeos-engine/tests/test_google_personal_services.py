import pytest
from runtime.google_personal_services import GoogleGmailMetadataProvider,GooglePeopleReadOnlyProvider,GMAIL_HOST,PEOPLE_HOST
from runtime.personal_services import ConnectorPolicyError,ConnectorValidationError

class Fake:
    def __init__(self): self.calls=[]
    def get_json(self,**kw):
        self.calls.append(kw)
        if kw["host"]==GMAIL_HOST and "/messages?" in kw["target"]: return {"messages":[{"id":"abc","threadId":"t"}]}
        if kw["host"]==GMAIL_HOST: return {"id":"abc","threadId":"t","payload":{"headers":[]}}
        if kw["host"]==PEOPLE_HOST and "connections" in kw["target"]: return {"connections":[{"resourceName":"people/c1","names":[]}]}
        return {"resourceName":"people/c1","names":[]}

def test_live_google_providers_disabled_by_default():
    f=Fake(); gmail=GoogleGmailMetadataProvider(lambda:"secret",f)
    contacts=GooglePeopleReadOnlyProvider(lambda:"secret",f)
    with pytest.raises(ConnectorPolicyError): gmail.list_metadata(account_alias="x",limit=1)
    with pytest.raises(ConnectorPolicyError): contacts.list_contacts(account_alias="x",limit=1)
    assert f.calls==[]

def test_gmail_uses_get_metadata_only_and_no_query_search():
    f=Fake(); p=GoogleGmailMetadataProvider(lambda:"secret",f,enabled=True)
    out=p.list_metadata(account_alias="primary",limit=1,label_ids=["INBOX"])
    assert len(out["messages"])==1 and len(f.calls)==2
    assert all(call["host"]==GMAIL_HOST for call in f.calls)
    assert all(call.get("bearer_token")=="secret" for call in f.calls)
    assert all("q=" not in call["target"] for call in f.calls)
    assert any("format=metadata" in call["target"] for call in f.calls)
    assert not any(word in call["target"].lower() for word in ["send","delete","modify","trash"] for call in f.calls)

def test_people_uses_read_only_connections_and_bounded_fields():
    f=Fake(); p=GooglePeopleReadOnlyProvider(lambda:"secret",f,enabled=True)
    p.list_contacts(account_alias="primary",limit=1,detail="names")
    assert len(f.calls)==1 and f.calls[0]["host"]==PEOPLE_HOST
    assert "/v1/people/me/connections?" in f.calls[0]["target"]
    assert "personFields=names" in f.calls[0]["target"]
    assert not any(word in f.calls[0]["target"].lower() for word in ["create","update","delete"])

def test_provider_validates_ids_before_network():
    f=Fake(); g=GoogleGmailMetadataProvider(lambda:"secret",f,enabled=True)
    with pytest.raises(ConnectorValidationError): g.get_metadata(account_alias="x",message_ref="../../x")
    c=GooglePeopleReadOnlyProvider(lambda:"secret",f,enabled=True)
    with pytest.raises(ConnectorValidationError): c.get_contact(account_alias="x",contact_ref="https://evil")
    assert f.calls==[]

def test_token_is_not_put_in_request_target_or_result():
    f=Fake(); p=GooglePeopleReadOnlyProvider(lambda:"TOPSECRET",f,enabled=True)
    out=p.list_contacts(account_alias="x",limit=1)
    assert "TOPSECRET" not in str(out)
    assert all("TOPSECRET" not in call["target"] for call in f.calls)
