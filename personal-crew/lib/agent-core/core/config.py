"""Runtime configuration (PLAN §2, §4).

Values come from the process environment and ``./.env`` (non-secret settings).
Credentials come from the environment or the macOS Keychain (``core.credentials``),
never from a plaintext credentials file, and never from ``./.env``: the keys in
``SECRET_SETTINGS`` are re-read from the credential store after loading, so a
value a ``.env`` file holds for one of them is discarded. Secrets live only here at runtime —
never logged, never placed into any LLM context (SI-6).
"""

from __future__ import annotations

from enum import Enum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from core.runtime_paths import RuntimeRootError, runtime_state_dir, runtime_state_file


# The source tree that runtime state must stay outside of: the Personal Crew app
# root (this file is personal-crew/lib/agent-core/core/config.py).
PROTOCOL_ROOT = Path(__file__).resolve().parents[3]

try:
    from enum import StrEnum
except ImportError:  # Python 3.9 compatibility for the bundled macOS runtime.
    class StrEnum(str, Enum):
        def __str__(self) -> str:
            return self.value


# Setting field -> credential key. pydantic-settings loads every field from ./.env,
# secrets included, so these are always replaced by the credential store's value
# (the environment, then the Keychain) or by the field default when it has none.
SECRET_SETTINGS = {
    "model_api_key": "MODEL_API_KEY",
    "icloud_app_password": "ICLOUD_APP_PASSWORD",
    "dashboard_token": "DASHBOARD_TOKEN",
    "brave_search_api_key": "BRAVE_SEARCH_API_KEY",
}


class SendMode(StrEnum):
    """Global side-effect gate (SI-9). Default is ``dry``."""

    DRY = "dry"
    LIVE = "live"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Only the working directory's .env, for non-secret settings. The plaintext
        # ~/Desktop/STUDIO_CREDENTIALS/credentials.env and the source-tree .env are no
        # longer read (2026-10-01): credentials come from the environment or Keychain.
        env_file=(".env",),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        protected_namespaces=(),
    )

    # --- locale / location ---
    tz: str = "Europe/Madrid"
    default_lat: float = 41.39
    default_lon: float = 2.17

    # --- safety (SI-9) ---
    send_mode: SendMode = SendMode.DRY
    live_action_types: str = ""
    policy_path: Path = Path("policy.yaml")

    # --- command whitelist (SI-5); comma-separated in the environment ---
    owner_handles: str = ""

    # --- storage ---
    # Runtime state follows the Venture protocol naming. Migration/rollback
    # evidence is still required before any runtime activation.
    db_path: Path = Field(
        default_factory=lambda: runtime_state_file(PROTOCOL_ROOT, "agent-core", "venture.sqlite")
    )

    # --- local model endpoints (OpenAI-compatible; LM Studio, D-003) ---
    orch_base_url: str = "http://127.0.0.1:1234/v1"
    orch_model: str = ""
    quar_base_url: str = "http://127.0.0.1:1234/v1"
    quar_model: str = ""
    embed_base_url: str = "http://127.0.0.1:1234/v1"
    embed_model: str = ""
    vision_base_url: str = "http://127.0.0.1:1234/v1"
    vision_model: str = ""
    stt_model_path: Path = Path("~/Models/speech/Qwen3-ASR-0.6B")
    model_api_key: str = "not-needed"

    # --- iCloud mail ---
    icloud_imap_user: str = ""
    icloud_app_password: str = ""

    # --- delivery (P2.S4) ---
    brief_delivery_target: str = ""  # iMessage handle for the morning brief

    # --- dashboard auth ---
    dashboard_token: str = ""

    # --- local research ---
    research_backend: str = "auto"
    searxng_base_url: str = "http://127.0.0.1:8080"
    brave_search_api_key: str = ""

    # --- image generation ---
    image_gen_base_url: str = "http://127.0.0.1:8188"
    image_gen_model: str = ""

    # --- relevant-paper library ---
    paper_library_dir: Path = Field(
        default_factory=lambda: runtime_state_dir(PROTOCOL_ROOT, "paper-library")
    )
    paper_download_max_bytes: int = 50_000_000
    paper_auto_download_min_score: float = 0.1
    paper_auto_download_max: int = 2

    @field_validator("send_mode", mode="before")
    @classmethod
    def _normalise_send_mode(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("research_backend", mode="before")
    @classmethod
    def _normalise_research_backend(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        backend = value.strip().lower()
        allowed = {"auto", "searxng", "brave", "duckduckgo"}
        if backend not in allowed:
            choices = ", ".join(sorted(allowed))
            raise ValueError(f"research_backend must be one of: {choices}")
        return backend

    @field_validator("db_path", "paper_library_dir", mode="before")
    @classmethod
    def _require_external_storage_path(cls, value: object) -> Path:
        """Reject relative or protocol-local writable storage overrides."""

        path = Path(value).expanduser() if isinstance(value, (str, Path)) else None
        if path is None or not path.is_absolute():
            raise ValueError("writable storage paths must be absolute")
        resolved = path.resolve()
        try:
            resolved.relative_to(PROTOCOL_ROOT.resolve())
        except ValueError:
            return resolved
        raise RuntimeRootError(
            f"writable storage path must be outside protocol source: {resolved}"
        )

    # --- credentials (environment, then the macOS Keychain) ---
    # core.credentials is the only reader; it never opens a credentials file.
    def model_post_init(self, __context) -> None:
        from core.credentials import cred_get

        # The credential store (the environment, then the macOS Keychain) is the
        # only source for these. Whatever pydantic-settings loaded for them from
        # ./.env is discarded: a .env secret is a plaintext credential file, and a
        # stale one used to shadow a freshly-rotated Keychain entry (the local
        # model returned 401 while .env still looked configured).
        for field, key in SECRET_SETTINGS.items():
            value = cred_get(key)
            setattr(self, field, value or type(self).model_fields[field].default)
        super().model_post_init(__context)

    @property
    def owner_handle_list(self) -> tuple[str, ...]:
        """OWNER_HANDLES parsed into a clean tuple (SI-5)."""
        return tuple(h.strip() for h in self.owner_handles.split(",") if h.strip())

    @property
    def live_action_type_list(self) -> tuple[str, ...]:
        """Action types allowed to execute live when SEND_MODE=live (SI-9)."""
        return tuple(a.strip() for a in self.live_action_types.split(",") if a.strip())


@lru_cache
def get_settings() -> Settings:
    """Process-wide settings singleton."""
    return Settings()
