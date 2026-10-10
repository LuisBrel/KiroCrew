"""Runtime composition root."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from .dispatcher import SkillDispatcher
from .encrypted_store import EncryptedLifeStore, EncryptedStoreError
from .migrations import MigrationManager
from .paths import default_data_dir, default_db_path, default_root
from .services import LifeOSServices
from .store import LifeStore


class RuntimeConfigurationError(RuntimeError):
    pass


@dataclass
class RuntimeContext:
    root: Path
    store: LifeStore
    services: LifeOSServices
    dispatcher: SkillDispatcher
    storage_backend: str = "plaintext"

    def close(self) -> None:
        try:
            self.services.close()
        finally:
            self.store.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def _backend_name(value: str | None) -> str:
    backend = (value or os.environ.get("LIFEOS_STORAGE_BACKEND") or "plaintext").strip()
    aliases = {
        "development_plain": "plaintext",
        "development_plaintext": "plaintext",
        "encrypted": "encrypted_memory",
        "encrypted_at_rest": "encrypted_memory",
    }
    backend = aliases.get(backend, backend)
    if backend not in {"plaintext", "encrypted_memory"}:
        raise RuntimeConfigurationError(f"unsupported storage backend: {backend}")
    return backend


def _database_passphrase(
    explicit: str | bytes | None,
    passphrase_env: str | None,
) -> str | bytes:
    if explicit is not None:
        return explicit
    env_name = passphrase_env or os.environ.get("LIFEOS_DB_PASSPHRASE_ENV")
    if env_name:
        if "=" in env_name:
            raise RuntimeConfigurationError(
                "database secret reference must be an environment-variable name"
            )
        value = os.environ.get(env_name)
        if not value:
            raise RuntimeConfigurationError(
                f"database passphrase environment variable is unset: {env_name}"
            )
        return value
    value = os.environ.get("LIFEOS_DB_PASSPHRASE")
    if value:
        return value
    raise RuntimeConfigurationError(
        "encrypted storage requires a deployment-owned database passphrase"
    )


def build_runtime(
    root=None,
    db=None,
    *,
    migrate: bool = True,
    storage_backend: str | None = None,
    passphrase: str | bytes | None = None,
    passphrase_env: str | None = None,
    adapters=None,
    model_fixtures=None,
    model_backends=None,
    model_secret_allowlist=None,
    allow_live_model_network: bool = False,
    live_model_activations=None,
    live_model_transports=None,
    model_sleep=None,
    research_fixtures=None,
    research_backends=None,
    allow_live_research_network: bool = False,
    enabled_research_providers=None,
    calendar_fixtures=None,
    calendar_backends=None,
    calendar_secret_allowlist=None,
    allow_live_calendar_network: bool = False,
    enabled_calendar_providers=None,
    calendar_scope_attestations=None,
    personal_email_fixtures=None,
    personal_contact_fixtures=None,
    personal_email_backends=None,
    personal_contact_backends=None,
    allow_live_personal_services_network: bool = False,
    enabled_personal_service_providers=None,
    personal_service_secret_allowlist=None,
    personal_service_scope_attestations=None,
    personal_service_http_client=None,
    enabled_scholarly_providers=None,
) -> RuntimeContext:
    root_path = default_root(root)
    backend = _backend_name(storage_backend)
    enabled_research = set(map(str, enabled_research_providers or ()))
    enabled_scholarly = set(map(str, enabled_scholarly_providers or ()))
    live_scholarly_research: set[str] = set()
    if enabled_scholarly:
        scholarly_config = json.loads(
            (root_path / "config" / "scholarly_status_providers.json").read_text(
                encoding="utf-8"
            )
        )
        scholarly_descriptors = {
            str(item["id"]): item for item in scholarly_config.get("providers", [])
        }
        unknown_scholarly = enabled_scholarly - set(scholarly_descriptors)
        if unknown_scholarly:
            raise RuntimeConfigurationError(
                "unknown scholarly provider activation: "
                + ", ".join(sorted(unknown_scholarly))
            )
        live_scholarly_research = {
            str(scholarly_descriptors[provider_id]["research_provider_id"])
            for provider_id in enabled_scholarly
            if bool(scholarly_descriptors[provider_id].get("network_access"))
        }
        missing_research = live_scholarly_research - enabled_research
        if missing_research:
            raise RuntimeConfigurationError(
                "scholarly provider activation requires matching research provider activation: "
                + ", ".join(sorted(missing_research))
            )
    if (
        (enabled_research or live_scholarly_research)
        and allow_live_research_network
        and backend != "encrypted_memory"
    ):
        raise RuntimeConfigurationError(
            "live research activation requires the authenticated encrypted canonical store"
        )
    if live_model_activations and backend != "encrypted_memory":
        raise RuntimeConfigurationError(
            "live-model activation requires the authenticated encrypted canonical store"
        )
    if enabled_calendar_providers and backend != "encrypted_memory":
        raise RuntimeConfigurationError(
            "live calendar activation requires the authenticated encrypted canonical store"
        )
    if enabled_personal_service_providers and backend != "encrypted_memory":
        raise RuntimeConfigurationError(
            "live personal-service activation requires the authenticated encrypted canonical store"
        )
    if enabled_personal_service_providers and not allow_live_personal_services_network:
        raise RuntimeConfigurationError(
            "live personal-service activation requires explicit deployment network authorization"
        )
    if db is None:
        db_path = (
            default_data_dir(root_path) / "state" / "lifeos.db.enc"
            if backend == "encrypted_memory"
            else default_db_path(root_path)
        )
    else:
        db_path = Path(db).expanduser().resolve()
    if backend == "encrypted_memory":
        secret = _database_passphrase(passphrase, passphrase_env)
        store = EncryptedLifeStore(db_path, secret, root_path)
    else:
        store = LifeStore(db_path, root_path)
    try:
        if migrate:
            MigrationManager(store, root_path).migrate(create_backup=False)
        from .model_provider import ModelGateway

        gateway = ModelGateway.from_config(
            root_path,
            store=store,
            fixture_responses=model_fixtures,
            injected_backends=model_backends,
            secret_allowlist=model_secret_allowlist,
            allow_live_network=allow_live_model_network,
            live_provider_activations=live_model_activations,
            live_transports=live_model_transports,
            sleep=model_sleep,
        )
        from .research import ResearchGateway
        cache_base = (
            db_path.parent.parent / "cache" / "research"
            if db_path.parent.name == "state"
            else db_path.parent / "research-cache"
        )
        research_gateway = ResearchGateway(
            root_path, store, cache_dir=cache_base,
            fixture_documents=research_fixtures,
            injected_backends=research_backends,
            allow_live_network=allow_live_research_network,
            enabled_live_providers=enabled_research_providers,
        )
        from .calendar_connector import CalendarGateway
        calendar_backend_map = dict(calendar_backends or {})
        if enabled_calendar_providers and "google_calendar_v3" in set(enabled_calendar_providers):
            if "google_calendar_v3" not in calendar_backend_map:
                from .google_calendar import GoogleCalendarReadOnlyBackend
                calendar_backend_map["google_calendar_v3"] = GoogleCalendarReadOnlyBackend()
        calendar_gateway = CalendarGateway(
            root_path, store, fixtures=calendar_fixtures,
            injected_backends=calendar_backend_map,
            secret_allowlist=calendar_secret_allowlist,
            allow_live_network=allow_live_calendar_network,
            enabled_live_providers=enabled_calendar_providers,
            scope_attestations=calendar_scope_attestations,
        )
        from .personal_services import (
            PersonalConnectorGateway, DisabledEmailProvider, DisabledContactsProvider,
            FixtureEmailProvider, FixtureContactsProvider,
        )
        email_provider_map = {"disabled_email": DisabledEmailProvider()}
        contacts_provider_map = {"disabled_contacts": DisabledContactsProvider()}
        if personal_email_fixtures is not None:
            email_provider_map["fixture_email"] = FixtureEmailProvider(personal_email_fixtures)
        if personal_contact_fixtures is not None:
            contacts_provider_map["fixture_contacts"] = FixtureContactsProvider(personal_contact_fixtures)
        email_provider_map.update(dict(personal_email_backends or {}))
        contacts_provider_map.update(dict(personal_contact_backends or {}))
        enabled_personal = set(enabled_personal_service_providers or [])
        scopes = dict(personal_service_scope_attestations or {})
        secret_refs = dict(personal_service_secret_allowlist or {})

        def token_resolver(key: str):
            env_name = secret_refs.get(key)
            if not isinstance(env_name, str) or not env_name or "=" in env_name:
                raise RuntimeConfigurationError(f"invalid external secret reference for {key}")
            def resolve() -> str:
                value = os.environ.get(env_name)
                if not value:
                    raise RuntimeConfigurationError(f"personal-service credential is unavailable: {key}")
                return value
            return resolve

        if "google_gmail_metadata" in enabled_personal and "google_gmail_metadata" not in email_provider_map:
            required = "https://www.googleapis.com/auth/gmail.metadata"
            if set(scopes.get("google_gmail_metadata", [])) != {required}:
                raise RuntimeConfigurationError("Gmail activation requires the exact metadata-only scope attestation")
            from .google_personal_services import GoogleGmailMetadataProvider, StrictGoogleJSONClient
            email_provider_map["google_gmail_metadata"] = GoogleGmailMetadataProvider(
                token_resolver=token_resolver("google_gmail_metadata_access_token"),
                client=personal_service_http_client or StrictGoogleJSONClient(), enabled=True,
            )
        if "google_people_readonly" in enabled_personal and "google_people_readonly" not in contacts_provider_map:
            required = "https://www.googleapis.com/auth/contacts.readonly"
            if set(scopes.get("google_people_readonly", [])) != {required}:
                raise RuntimeConfigurationError("Google People activation requires the exact read-only scope attestation")
            from .google_personal_services import GooglePeopleReadOnlyProvider, StrictGoogleJSONClient
            contacts_provider_map["google_people_readonly"] = GooglePeopleReadOnlyProvider(
                token_resolver=token_resolver("google_people_readonly_access_token"),
                client=personal_service_http_client or StrictGoogleJSONClient(), enabled=True,
            )
        installed_live = {
            str(getattr(provider, "provider_id", provider_id))
            for provider_id, provider in [*email_provider_map.items(), *contacts_provider_map.items()]
            if bool(getattr(provider, "live", False)) and bool(getattr(provider, "enabled", False))
        }
        if installed_live - enabled_personal:
            raise RuntimeConfigurationError("enabled live personal-service backend lacks deployment activation")
        personal_gateway = PersonalConnectorGateway(
            store, email_providers=email_provider_map, contacts_providers=contacts_provider_map,
        )
        services = LifeOSServices(
            store, root_path, model_gateway=gateway, research_gateway=research_gateway,
            calendar_gateway=calendar_gateway, personal_gateway=personal_gateway,
            enabled_scholarly_providers=enabled_scholarly_providers,
        )
        dispatcher = SkillDispatcher(services, root_path, adapters=adapters)
        return RuntimeContext(root_path, store, services, dispatcher, backend)
    except Exception:
        store.close()
        raise


__all__ = [
    "RuntimeContext",
    "RuntimeConfigurationError",
    "build_runtime",
]
