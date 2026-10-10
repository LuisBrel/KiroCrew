from datetime import datetime,timedelta,timezone
from pathlib import Path
import tempfile,pytest
from runtime.store import LifeStore
from runtime.personal_services import PersonalConnectorGateway,FixtureEmailProvider,ConnectorPolicyError
from runtime.personal_services_control import PersonalServicesControl

def exp(): return (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
def make():
    td=tempfile.TemporaryDirectory(); s=LifeStore(Path(td.name)/"x.db")
    g=PersonalConnectorGateway(s,email_providers={"fixture_email":FixtureEmailProvider()})
    return td,s,g,PersonalServicesControl(g)

def test_commands_require_user_and_are_allowlisted():
    td,s,g,c=make()
    with pytest.raises(ConnectorPolicyError): c.execute("personal_connector_grant_create",{"service":"email"},actor="agent")
    with pytest.raises(ConnectorPolicyError): c.execute("generic_skill",{},actor="user")
    s.close(); td.cleanup()

def test_grant_and_notification_lifecycle_with_redacted_view():
    td,s,g,c=make()
    grant=c.execute("personal_connector_grant_create",{"service":"email","agent_id":"personal_admin_agent","provider":"fixture_email","account_alias":"primary","operations":["list_metadata"],"detail_ceiling":"metadata","expires_at":exp()})
    nid=c.execute("local_notification_create",{"title":"Review agenda"})["notification_id"]
    view=c.redacted_status()
    assert view["grants"][0]["id"]==grant["grant_id"]
    assert view["notifications"][0]["id"]==nid and "body" not in view["notifications"][0]
    assert view["raw_email_content_exposed"] is False and view["external_mutation_available"] is False
    c.execute("local_notification_dismiss",{"notification_id":nid})
    c.execute("personal_connector_grant_revoke",{"grant_id":grant["grant_id"]})
    view=c.redacted_status(); assert view["grants"][0]["revoked"] is True
    s.close(); td.cleanup()
