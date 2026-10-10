#!/bin/bash
# google-auth-setup.sh - (re)authorize Google services into the macOS Keychain.
#
# Saved copy of the setup Luis ran on 2026-09-17, so it can be re-run when:
#   - Google expires the refresh token (Testing-mode apps: every 7 days)
#   - scopes need to change (e.g. the 2026-09-17 expansion: youtube.upload,
#     youtube.force-ssl, contacts.other.readonly, gmail.settings.basic, full
#     calendar, postmaster.readonly)
#   - the OAuth client credentials are replaced
#
# Re-consent note (2026-09-17): the OAuth client config is reused from the
# Keychain, so when it is already stored NO file picker appears - just approve
# the consent screen in the browser.
#
# Stores:
#   service io.kirocrew.google
#     account oauth-client      -> OAuth desktop client config (JSON)
#     account oauth-authorized  -> authorized user credentials (+ refresh token)
#
# No token.json is created; secrets live only in the Keychain.

if [ "$(uname -s)" != "Darwin" ]; then
    echo "ERROR: google-auth-setup.sh runs only on macOS: it stores the Google OAuth" >&2
    echo "secrets in the macOS Keychain, and nothing else may hold them." >&2
    exit 1
fi

AUTH_HOME="$HOME/.local/share/kiro-google-auth"

mkdir -p "$AUTH_HOME"

if [ ! -x "$AUTH_HOME/.venv/bin/python" ]; then
    python3 -m venv "$AUTH_HOME/.venv"
fi

"$AUTH_HOME/.venv/bin/python" -m pip install --quiet --upgrade \
    pip \
    keyring \
    google-auth \
    google-auth-oauthlib \
    google-api-python-client \
    google-auth-httplib2

# Reuse the OAuth client config already in the Keychain when present (this is
# the normal case for a re-consent): no file picker, no hunting for the JSON.
CLIENT_FROM_KEYCHAIN=0
if "$AUTH_HOME/.venv/bin/python" - <<'PY'
import json
import sys

try:
    from keyring.backends import macOS  # the Keychain itself, never keyring's default backend

    raw = macOS.Keyring().get_password("io.kirocrew.google", "oauth-client")
    cfg = json.loads(raw) if raw else None
    sys.exit(0 if cfg and "installed" in cfg else 1)
except Exception:
    sys.exit(1)
PY
then
    CLIENT_FROM_KEYCHAIN=1
fi

if [ "$CLIENT_FROM_KEYCHAIN" = "1" ]; then
    echo "[x] Reusing the OAuth client config already stored in the Keychain."
    CRED_PATH=""
else
    echo ""
    echo "A file picker will open."
    echo "Select the Google OAuth credentials JSON you downloaded."
    echo ""

    CRED_PATH="$(
        osascript -e 'POSIX path of (choose file with prompt "Choose your Google OAuth credentials JSON file")'
    )"

    if [ -z "$CRED_PATH" ]; then
        echo "No file selected."
        exit 1
    fi
fi

export CRED_PATH

"$AUTH_HOME/.venv/bin/python" <<'PY'
import json
import os
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from keyring.backends import macOS

# The macOS Keychain backend itself. keyring's configured default can be another
# backend (PYTHON_KEYRING_BACKEND, keyringrc.cfg, a plaintext keyrings.alt file),
# and the refresh token must never land anywhere but the Keychain.
keyring = macOS.Keyring()

SERVICE = "io.kirocrew.google"
CLIENT_ACCOUNT = "oauth-client"
AUTHORIZED_ACCOUNT = "oauth-authorized"

SCOPES = [
    # Gmail
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.settings.basic",     # filters, vacation
    # Drive
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/drive.activity.readonly",
    # Docs / Sheets / Slides
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/presentations",
    # Calendar (full: events + calendar list + ACL/sharing)
    "https://www.googleapis.com/auth/calendar",
    # Tasks
    "https://www.googleapis.com/auth/tasks",
    # Contacts / People
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly",  # other contacts
    # Forms
    "https://www.googleapis.com/auth/forms.body",
    "https://www.googleapis.com/auth/forms.responses.readonly",
    # YouTube
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",           # video upload
    "https://www.googleapis.com/auth/youtube.force-ssl",        # captions, moderation
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    # Postmaster Tools
    "https://www.googleapis.com/auth/postmaster.traffic.readonly",
]

cred_path = os.environ.get("CRED_PATH", "").strip()
if cred_path:
    path = Path(cred_path).expanduser().resolve()

    print()
    print("Selected:")
    print(path)
    print()

    if not path.is_file():
        raise SystemExit("ERROR: Selected file does not exist.")

    try:
        with path.open("r", encoding="utf-8") as f:
            client_config = json.load(f)
    except Exception as e:
        raise SystemExit(f"ERROR: Could not read JSON: {e}")
else:
    stored = keyring.get_password(SERVICE, CLIENT_ACCOUNT)
    if not stored:
        raise SystemExit(
            "ERROR: no OAuth client config in the Keychain - re-run and pick"
            " the credentials JSON file."
        )
    client_config = json.loads(stored)
    print("[x] Using the OAuth client config from the Keychain.")

if "installed" not in client_config:
    raise SystemExit(
        "ERROR: This is not a Google Desktop OAuth client credentials file."
    )

installed = client_config["installed"]

if not installed.get("client_id") or not installed.get("client_secret"):
    raise SystemExit(
        "ERROR: Google client_id/client_secret missing from credentials file."
    )

print("Keychain backend: macOS Keychain (%s)" % type(keyring).__module__)
print()

print("Storing OAuth client configuration in macOS Keychain...")

keyring.set_password(
    SERVICE,
    CLIENT_ACCOUNT,
    json.dumps(client_config),
)

print("[x] OAuth client configuration stored.")
print()
print("Opening Google authorization in your browser...")
print()

flow = InstalledAppFlow.from_client_config(
    client_config,
    SCOPES,
)

credentials = flow.run_local_server(
    host="localhost",
    port=0,
    access_type="offline",
    prompt="consent",
    open_browser=True,
)

if not credentials.refresh_token:
    print()
    print("WARNING: Google did not return a refresh token.")
    print("The authorization will still be stored, but persistent access")
    print("may require authorizing again.")

keyring.set_password(
    SERVICE,
    AUTHORIZED_ACCOUNT,
    credentials.to_json(),
)

client_check = keyring.get_password(
    SERVICE,
    CLIENT_ACCOUNT,
)

authorized_check = keyring.get_password(
    SERVICE,
    AUTHORIZED_ACCOUNT,
)

if not client_check or not authorized_check:
    raise SystemExit("ERROR: Keychain verification failed.")

print()
print("============================================")
print("SUCCESS")
print("============================================")
print()
print("Stored in macOS Keychain:")
print()
print(f"Service: {SERVICE}")
print(f"  Account: {CLIENT_ACCOUNT}")
print(f"  Account: {AUTHORIZED_ACCOUNT}")
print()
print("Refresh token present:", bool(credentials.refresh_token))
print()
print("No token.json was created.")
print("The downloaded credentials JSON was NOT deleted.")
print("============================================")
PY
