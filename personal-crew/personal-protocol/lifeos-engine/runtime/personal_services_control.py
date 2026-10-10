"""Explicit-user command and redacted-view façade for personal connectors."""
from __future__ import annotations
from typing import Any, Mapping
from .personal_services import PersonalConnectorGateway, ConnectorPolicyError

COMMANDS={
 "personal_connector_grant_create","personal_connector_grant_revoke",
 "local_notification_create","local_notification_dismiss","local_notification_snooze",
}

class PersonalServicesControl:
    def __init__(self,gateway: PersonalConnectorGateway): self.gateway=gateway

    def execute(self, command: str, payload: Mapping[str,Any], *, actor: str="user") -> Mapping[str,Any]:
        if actor != "user": raise ConnectorPolicyError("personal-service commands require the explicit user")
        if command not in COMMANDS: raise ConnectorPolicyError("command is not allow-listed")
        p=dict(payload)
        if command=="personal_connector_grant_create":
            return {"grant_id":self.gateway.create_grant(actor=actor,**p),"state":"active"}
        if command=="personal_connector_grant_revoke":
            return {"grant_id":self.gateway.revoke_grant(p["grant_id"],actor=actor),"state":"revoked"}
        if command=="local_notification_create":
            return {"notification_id":self.gateway.create_notification(actor=actor,**p),"state":"pending"}
        if command=="local_notification_dismiss":
            return {"notification_id":self.gateway.dismiss_notification(p["notification_id"],actor=actor),"state":"dismissed"}
        if command=="local_notification_snooze":
            return {"notification_id":self.gateway.snooze_notification(p["notification_id"],until=p["until"],actor=actor),"state":"snoozed"}
        raise ConnectorPolicyError("unsupported command")

    def redacted_status(self, *, limit: int=100) -> Mapping[str,Any]:
        grants=[]
        for row in self.gateway.store.query(object_types=["personal_connector_grant"],max_sensitivity="sensitive",limit=limit):
            p=row["payload"]
            grants.append({"id":p["id"],"service":p["service"],"agent_id":p["agent_id"],
                "provider":p["provider"],"account_alias":p["account_alias"],"operations":p["operations"],
                "detail_ceiling":p["detail_ceiling"],"expires_at":p["expires_at"],
                "revoked":bool(p.get("revoked_at")),"request_total":p["request_total"],
                "item_limit":p["item_limit"]})
        activity=[]
        for row in self.gateway.store.query(object_types=["connector_request_record"],max_sensitivity="private",limit=limit):
            p=row["payload"]
            activity.append({k:p.get(k) for k in ("grant_id","service","provider","agent_id","operation","outcome","item_count","response_bytes","external_untrusted","prompt_injection_taint","error_class","at")})
        notifications=[]
        for p in self.gateway.list_notifications(states=("pending","snoozed","dismissed"),limit=limit):
            notifications.append({k:p.get(k) for k in ("id","title","due_at","priority","state","source_type","sensitivity","external_untrusted","created_at","updated_at")})
        return {"grants":grants,"activity":activity,"notifications":notifications,
                "raw_email_content_exposed":False,"raw_contact_content_exposed":False,
                "provider_identifiers_exposed":False,"external_mutation_available":False}
