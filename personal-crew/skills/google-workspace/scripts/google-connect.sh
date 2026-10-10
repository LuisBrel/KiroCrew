#!/bin/bash
# google-connect.sh - one-shot installer + verifier for the Keychain-backed
# Google CLI (`gapi`). Safe to re-run at any time.
#
#  1. installs the Google API client libraries into the existing venv
#  2. installs the `gapi` launcher into ~/.local/bin
#  3. checks the Keychain entries exist (values are never shown or printed)
#  4. runs `gapi status` - a live connection check across your Google services
#
# Secret-safety: this script prints no token material. If macOS asks whether
# "python3" may access the item "io.kirocrew.google" in your keychain, click
# ALWAYS ALLOW - that is what lets unattended agent sessions use it later.

if [ "$(uname -s)" != "Darwin" ]; then
    echo "ERROR: google-connect.sh runs only on macOS (gapi reads the macOS Keychain)." >&2
    exit 1
fi

AUTH_HOME="$HOME/.local/share/kiro-google-auth"
PY="$AUTH_HOME/.venv/bin/python"
# The launcher runs the gapi.py beside this script: run this script from the
# Personal Crew app (skills/google-workspace/scripts/) so `gapi` is the app's
# current copy, not an older one left in $AUTH_HOME.
HERE="$(cd "$(dirname "$0")" && pwd)"
GAPI="$HERE/gapi.py"
if [ ! -f "$GAPI" ]; then
    echo "ERROR: gapi.py not found beside this script ($HERE)."
    exit 1
fi

if [ ! -x "$PY" ]; then
    echo "ERROR: venv not found at $AUTH_HOME/.venv"
    echo "Run your original Google auth setup first (google-auth-setup.sh)."
    exit 1
fi

echo "== 1/4  Installing Google API client libraries =="
"$PY" -m pip install --quiet --disable-pip-version-check --upgrade \
    google-api-python-client google-auth-httplib2
if [ $? -ne 0 ]; then
    echo "   ERROR: pip install failed (network?). Re-run when online."
    exit 1
fi
echo "   OK"

echo "== 2/4  Installing launcher =="
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/gapi" <<EOF
#!/bin/sh
exec "$PY" "$GAPI" "\$@"
EOF
chmod +x "$HOME/.local/bin/gapi"
echo "   OK -> $HOME/.local/bin/gapi (runs $GAPI)"

echo "== 3/4  Checking Keychain entries (values never shown) =="
"$PY" - <<'PYCHECK'
import sys
from keyring.backends import macOS  # the Keychain itself, never keyring's default backend

keyring = macOS.Keyring()
svc = "io.kirocrew.google"
missing = []
for acct in ("oauth-client", "oauth-authorized"):
    v = keyring.get_password(svc, acct)
    print("   %-18s %s" % (acct, "present" if v else "MISSING"))
    if not v:
        missing.append(acct)
sys.exit(1 if missing else 0)
PYCHECK
if [ $? -ne 0 ]; then
    echo "   ERROR: missing Keychain entries - re-run google-auth-setup.sh."
    exit 1
fi

echo "== 4/4  Live connection check =="
"$PY" "$GAPI" status
rc=$?
echo
if [ $rc -eq 0 ]; then
    echo "DONE - connection healthy. Try:  gapi gmail list --max 5"
elif [ $rc -eq 2 ]; then
    echo "DONE with warnings - some services failed; see FAIL rows above."
else
    echo "FAILED (rc=$rc)."
    echo "If macOS asked about keychain access and you did not choose Always Allow,"
    echo "re-run this script and choose Always Allow on the prompt."
fi
exit $rc
