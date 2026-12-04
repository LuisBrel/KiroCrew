#!/usr/bin/env python3
"""gapi - Google Workspace/API CLI for KiroCrew, backed by the macOS Keychain.

Credentials live ONLY in the macOS Keychain:

    service : io.kirocrew.google
    account : oauth-client       (OAuth desktop client config, for re-auth)
    account : oauth-authorized   (authorized user credentials + refresh token)

Secret-safety contract (do not weaken):
  * Secrets are read into process memory only - never printed, never written
    to disk, never exported by any command.
  * Every printed line passes through scrub(): any known secret value is
    replaced with [redacted] before it reaches the terminal.
  * There is deliberately NO command that dumps Keychain contents.

Groups: gmail | drive | cal | tasks | docs | sheets | slides | contacts |
        forms | yt | raw | status
Output is JSON (machine-readable). Run `gapi <group> -h` for options.

Gmail write verbs (each previews without --confirm):
  gmail trash <ids...>            move to Trash (recoverable, up to 100 per call)
  gmail untrash <ids...>          move out of Trash
  gmail archive <ids...>          remove INBOX (up to 1000 per call, batchModify)
  gmail batch <ids...> --add A --remove B
  gmail delete                    refused: no permanent deletion from this CLI
  gmail modify <id> --add/--remove   one message, single label change
"""

import argparse
import base64
import fcntl
import hashlib
import hmac
import json
import os
import secrets
import socket
import stat
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

SERVICE = "io.kirocrew.google"
CLIENT_ACCOUNT = "oauth-client"
AUTHORIZED_ACCOUNT = "oauth-authorized"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.settings.basic",   # filters, vacation
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/drive.activity.readonly",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/presentations",
    "https://www.googleapis.com/auth/calendar",               # full: events + list + acl
    "https://www.googleapis.com/auth/tasks",
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly",  # other contacts
    "https://www.googleapis.com/auth/forms.body",
    "https://www.googleapis.com/auth/forms.responses.readonly",
    "https://www.googleapis.com/auth/postmaster.traffic.readonly",    # Postmaster Tools
]

socket.setdefaulttimeout(30)  # never hang on a wedged connection

# ---------------------------------------------------------------------------
# secret handling
# ---------------------------------------------------------------------------
_SECRETS = []


def _register_secret(value):
    if isinstance(value, str) and len(value) >= 8:
        _SECRETS.append(value)


def scrub(text):
    for s in _SECRETS:
        if s:
            text = text.replace(s, "[redacted]")
    return text


def die(msg, code=1):
    print(scrub("ERROR: " + str(msg)), file=sys.stderr)
    sys.exit(code)


def jprint(obj):
    print(scrub(json.dumps(obj, indent=2, ensure_ascii=False, default=str)))


def clean_error(e):
    try:
        from googleapiclient.errors import HttpError

        if isinstance(e, HttpError):
            try:
                payload = json.loads(e.content.decode("utf-8", "replace"))
                return "HTTP %s: %s" % (
                    e.resp.status,
                    payload.get("error", {}).get("message", e.resp.reason),
                )
            except Exception:
                return "HTTP %s: %s" % (
                    getattr(e.resp, "status", "?"),
                    getattr(e.resp, "reason", "?"),
                )
    except Exception:
        pass
    return "%s: %s" % (type(e).__name__, e)


def run(request):
    from googleapiclient.errors import HttpError

    try:
        return request.execute()
    except HttpError as e:
        die(clean_error(e))
    except Exception as e:
        die("%s: %s" % (type(e).__name__, e))


# ---------------------------------------------------------------------------
# credentials + services
# ---------------------------------------------------------------------------
_CREDS = None


def keychain():
    """The macOS Keychain backend itself, never keyring's configured default.

    keyring picks its default backend from PYTHON_KEYRING_BACKEND, keyringrc.cfg
    or installed plugins, and its chainer falls through to lower-priority ones
    (keyrings.alt keeps plaintext files). The OAuth secrets live only in the
    macOS Keychain, so every read and write goes to that backend or stops.
    """
    if sys.platform != "darwin":
        die("gapi reads its Google credentials from the macOS Keychain only;"
            " this host is %s" % sys.platform)
    try:
        from keyring.backends import macOS
    except ImportError as e:
        die("missing dependency (%s) - run google-connect.sh first" % e)
    return macOS.Keyring()


def _normalize_credential_blob(info):
    """Accept both credential shapes found in the Keychain, without secrets.

    Two writers exist: google-auth's ``Credentials.to_json()`` (keys ``token``,
    ``scopes`` as a list) and an older token-response blob (``access_token``,
    ``expires_in``, ``scopes`` as one space-delimited string). google-auth
    iterates ``scopes``, so a string there becomes one scope per CHARACTER and
    every refresh dies with ``invalid_scope``; a missing ``token`` key makes a
    still-valid cached token look absent. Both are normalized here.
    """
    if not isinstance(info, dict):
        return info
    info = dict(info)
    if not info.get("token") and info.get("access_token"):
        info["token"] = info["access_token"]
    scopes = info.get("scopes")
    if isinstance(scopes, str):
        info["scopes"] = scopes.split()
    elif isinstance(scopes, list) and len(scopes) == 1 and isinstance(scopes[0], str) and " " in scopes[0]:
        info["scopes"] = scopes[0].split()
    if isinstance(info.get("expiry"), str) and not info["expiry"].endswith("Z"):
        # naive ISO timestamp written by the older blob: treat it as UTC
        info["expiry"] = info["expiry"] + "Z"
    return info


def creds():
    global _CREDS
    if _CREDS is not None:
        return _CREDS
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
    except ImportError as e:
        die("missing dependency (%s) - run google-connect.sh first" % e)

    store = keychain()
    try:
        raw = store.get_password(SERVICE, AUTHORIZED_ACCOUNT)
    except Exception as e:
        die("Keychain read failed (%s)" % e)

    if not raw:
        die(
            "no authorized credentials in Keychain (service=%s account=%s)"
            " - run the Google auth setup first" % (SERVICE, AUTHORIZED_ACCOUNT)
        )
    try:
        info = json.loads(raw)
    except Exception:
        die("stored credentials are not valid JSON")

    info = _normalize_credential_blob(info)

    _register_secret(info.get("client_secret"))
    _register_secret(info.get("refresh_token"))
    _register_secret(info.get("token"))

    # Refresh with the scopes the TOKEN was actually granted (stored in the
    # blob). SCOPES is the *desired* set for the consent flow; using it here
    # breaks refresh with invalid_scope the moment the desired set grows
    # (learned 2026-09-17). Fall back to SCOPES only when the blob has none.
    c = Credentials.from_authorized_user_info(info, info.get("scopes") or SCOPES)
    if not c.valid:
        if not c.refresh_token:
            die("stored credentials have no refresh token - re-run the auth setup")
        try:
            c.refresh(Request())
        except Exception as e:
            die(
                "token refresh failed (%s) - if the OAuth app is still in Testing"
                " mode, Google expires refresh tokens every 7 days; re-run the"
                " auth setup or publish the app in Google Cloud Console"
                % clean_error(e)
            )
        _register_secret(c.token)
    _CREDS = c
    return c


_DEFAULT_VERSIONS = {
    "drive": "v3",
    "calendar": "v3",
    "sheets": "v4",
    "youtube": "v3",
    "youtubeAnalytics": "v2",
}


def api(name, version=None):
    if name in {"youtube", "youtubeAnalytics"}:
        die("YouTube API access is disabled here; use Ego Lite through Laya")
    try:
        from googleapiclient.discovery import build
    except ImportError:
        die("google-api-python-client is missing - run google-connect.sh first")
    version = version or _DEFAULT_VERSIONS.get(name, "v1")
    cred = creds()
    try:
        return build(name, version, credentials=cred, cache_discovery=False)
    except Exception:
        # Bundled static discovery doc missing/stale -> fetch live from Google.
        return build(
            name,
            version,
            credentials=cred,
            cache_discovery=False,
            static_discovery=False,
        )


def _json_arg(text, what):
    try:
        return json.loads(text)
    except Exception as e:
        die("invalid JSON for %s (%s)" % (what, e))


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------
def cmd_status(a):
    c = creds()
    rows = []

    def add(label, status, detail=""):
        rows.append({"service": label, "status": status, "detail": detail})

    account = None

    try:
        p = api("gmail").users().getProfile(userId="me").execute()
        account = p.get("emailAddress")
        add("gmail", "OK", "%s, %s messages" % (account, p.get("messagesTotal")))
    except Exception as e:
        add("gmail", "FAIL", clean_error(e))

    try:
        d = api("drive").about().get(fields="user,storageQuota").execute()
        q = d.get("storageQuota", {})
        usage = int(q.get("usage", 0)) / 1e9
        limit = int(q.get("limit", 0)) / 1e9
        detail = "%.2f GB of %.2f GB used" % (usage, limit) if limit else "%.2f GB used" % usage
        add("drive", "OK", detail)
    except Exception as e:
        add("drive", "FAIL", clean_error(e))

    try:
        cl = (
            api("calendar", "v3")
            .calendarList()
            .list(maxResults=50, fields="items(id,summary,primary)")
            .execute()
        )
        items = cl.get("items", [])
        prim = next((i.get("summary") for i in items if i.get("primary")), "?")
        add("calendar", "OK", "%d calendars (primary: %s)" % (len(items), prim))
    except Exception as e:
        add("calendar", "FAIL", clean_error(e))

    try:
        tl = api("tasks").tasklists().list(maxResults=50, fields="items(id,title)").execute()
        add("tasks", "OK", "%d task lists" % len(tl.get("items", [])))
    except Exception as e:
        add("tasks", "FAIL", clean_error(e))

    try:
        pc = (
            api("people")
            .people()
            .connections()
            .list(resourceName="people/me", pageSize=5, personFields="names")
            .execute()
        )
        n = pc.get("totalPeople")
        if n is not None:
            detail = "%d connections (probe page of 5)" % n
        else:
            detail = "%d shown (probe page of 5)" % len(pc.get("connections", []))
        add("contacts", "OK", detail)
    except Exception as e:
        add("contacts", "FAIL", clean_error(e))

    add("youtube", "EGO_ONLY", "Use Ego Lite through Laya; gapi does not access YouTube")

    for svc_name, need in (
        ("docs", "document id"),
        ("sheets", "spreadsheet id"),
        ("slides", "presentation id"),
        ("forms", "form id"),
    ):
        add(svc_name, "--", "scope granted; needs a %s to probe" % need)

    expired = (
        c.expiry.strftime("%Y-%m-%dT%H:%M:%SZ")
        if getattr(c, "expiry", None)
        else "unknown"
    )
    overall = "OK" if all(r["status"] != "FAIL" for r in rows) else "PARTIAL"

    if a.json:
        jprint(
            {
                "granted_scopes": sorted(c.scopes or []),
                "result": overall,
                "account": account,
                "token_expires": expired,
                "scopes_granted": len(c.scopes or SCOPES),
                "services": rows,
            }
        )
    else:
        print(scrub("auth        OK   access token valid until %s" % expired))
        if account:
            print(scrub("account     %s" % account))
        for r in rows:
            print(scrub("%-10s  %-4s %s" % (r["service"], r["status"], r["detail"])))
        print(scrub("result      %s" % overall))

    if any(r["status"] == "FAIL" for r in rows):
        sys.exit(2)


# ---------------------------------------------------------------------------
# gmail
# ---------------------------------------------------------------------------
def _gmail_label_id(svc, name_or_id):
    for l in run(svc.users().labels().list(userId="me")).get("labels", []):
        if l.get("id") == name_or_id or (l.get("name") or "").lower() == name_or_id.lower():
            return l["id"]
    die("unknown gmail label: %s (see: gapi gmail labels)" % name_or_id)


def cmd_gmail_attach(a):
    att = run(
        api("gmail")
        .users()
        .messages()
        .attachments()
        .get(userId="me", messageId=a.message_id, id=a.attachment_id)
    )
    data = base64.urlsafe_b64decode((att.get("data") or "") + "===")
    out = os.path.expanduser(a.out or ("attachment-%s" % a.attachment_id[-12:]))
    with open(out, "wb") as fh:
        fh.write(data)
    jprint({"saved": os.path.abspath(out), "bytes": len(data)})


def cmd_gmail_modify(a):
    svc = api("gmail")
    body = {}
    if a.add:
        body["addLabelIds"] = [_gmail_label_id(svc, s.strip()) for s in a.add.split(",") if s.strip()]
    if a.remove:
        body["removeLabelIds"] = [_gmail_label_id(svc, s.strip()) for s in a.remove.split(",") if s.strip()]
    if not body:
        die("nothing to do: pass --add and/or --remove (e.g. --remove UNREAD, --remove INBOX to archive)")
    r = run(svc.users().messages().modify(userId="me", id=a.message_id, body=body))
    jprint({"id": r.get("id"), "labelIds": r.get("labelIds")})


# Bulk mail actions. Gmail has no batch trash/untrash method, so those loop one
# message at a time and report every id; label changes go through the single
# documented batchModify endpoint instead of N modify calls.
_MAX_MAIL_TRASH = 100
_MAX_MAIL_BATCH = 1000


def _mail_ids(values):
    """Message ids from repeated or comma/space separated arguments."""
    if isinstance(values, str):
        values = [values]
    out, seen = [], set()
    for chunk in values or []:
        for part in str(chunk).replace(",", " ").split():
            if part and part not in seen:
                seen.add(part)
                out.append(part)
    return out


def _mail_ids_checked(values, cap):
    ids = _mail_ids(values)
    if not ids:
        die("nothing to do: pass at least one message id")
    if len(ids) > cap:
        die("too many message ids in one call: %s (max %s)" % (len(ids), cap))
    return ids


def _label_ids(svc, spec):
    return [_gmail_label_id(svc, part.strip()) for part in (spec or "").split(",") if part.strip()]


def _gmail_trash_like(a, verb):
    ids = _mail_ids_checked(getattr(a, "message_ids", None), _MAX_MAIL_TRASH)
    if not a.confirm:
        jprint(
            {
                "mode": "preview",
                "note": "nothing sent; add --confirm to execute",
                "action": verb,
                "count": len(ids),
                "ids": ids,
            }
        )
        return
    svc = api("gmail")
    results = []
    for mid in ids:
        try:
            r = getattr(svc.users().messages(), verb)(userId="me", id=mid).execute()
            results.append({"id": mid, "ok": True, "labelIds": r.get("labelIds")})
        except Exception as e:  # one bad id must not hide the others
            results.append({"id": mid, "ok": False, "error": clean_error(e)[:300]})
    done = sum(1 for r in results if r["ok"])
    jprint({"action": verb, "count": len(ids), "ok_count": done,
            "failed_count": len(ids) - done, "results": results})
    if done != len(ids):
        sys.exit(1)


def cmd_gmail_trash(a):
    _gmail_trash_like(a, "trash")


def cmd_gmail_untrash(a):
    _gmail_trash_like(a, "untrash")


def cmd_gmail_archive(a):
    ids = _mail_ids_checked(getattr(a, "message_ids", None), _MAX_MAIL_BATCH)
    _gmail_batch_modify(a, ids, remove="INBOX", verb="archive")


def cmd_gmail_batch(a):
    ids = _mail_ids_checked(a.ids, _MAX_MAIL_BATCH)
    if not (a.add or a.remove):
        die("nothing to do: pass --add and/or --remove (--remove INBOX archives)")
    _gmail_batch_modify(a, ids, verb="batch")


def _gmail_batch_modify(a, ids, verb, add=None, remove=None):
    add_spec = add if add is not None else (getattr(a, "add", None) or "")
    remove_spec = remove if remove is not None else (getattr(a, "remove", None) or "")
    if not a.confirm:
        jprint(
            {
                "mode": "preview",
                "note": "nothing sent; add --confirm to execute",
                "action": verb,
                "count": len(ids),
                "ids": ids,
                "add": [p.strip() for p in add_spec.split(",") if p.strip()],
                "remove": [p.strip() for p in remove_spec.split(",") if p.strip()],
            }
        )
        return
    svc = api("gmail")
    body = {"ids": ids}
    if add_spec:
        body["addLabelIds"] = _label_ids(svc, add_spec)
    if remove_spec:
        body["removeLabelIds"] = _label_ids(svc, remove_spec)
    try:
        run(svc.users().messages().batchModify(userId="me", body=body))
    except SystemExit:
        raise
    except Exception as e:
        die(clean_error(e))
    jprint({"action": verb, "count": len(ids), "ok_count": len(ids), "failed_count": 0,
            "addLabelIds": body.get("addLabelIds", []),
            "removeLabelIds": body.get("removeLabelIds", [])})


def cmd_gmail_delete(a):
    die(
        "permanent deletion is not supported by this CLI: use `gapi gmail trash` "
        "(recoverable) or `gapi gmail archive`. Emptying Trash stays a human action."
    )


def cmd_gmail_label_create(a):
    r = run(
        api("gmail")
        .users()
        .labels()
        .create(
            userId="me",
            body={"name": a.name, "labelListVisibility": "labelShow",
                  "messageListVisibility": "show"},
        )
    )
    jprint({"created": True, "id": r.get("id"), "name": r.get("name")})


def cmd_gmail_drafts(a):
    svc = api("gmail")
    r = run(svc.users().drafts().list(userId="me", maxResults=a.max))
    out = []
    for d in (r.get("drafts") or [])[: a.max]:
        det = run(svc.users().drafts().get(userId="me", id=d["id"], format="metadata"))
        m = det.get("message") or {}
        hdrs = {h["name"]: h["value"] for h in ((m.get("payload") or {}).get("headers") or [])}
        out.append({"draftId": d["id"], "messageId": m.get("id"), "to": hdrs.get("To"),
                    "subject": hdrs.get("Subject"), "date": hdrs.get("Date")})
    jprint({"count": len(out), "drafts": out})


def cmd_gmail_draft_send(a):
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing sent - add --confirm to send this draft",
                "draft_id": a.draft_id})
        return
    r = run(api("gmail").users().drafts().send(userId="me", body={"id": a.draft_id}))
    jprint({"sent": True, "id": r.get("id"), "threadId": r.get("threadId")})


def cmd_gmail_filters(a):
    r = run(api("gmail").users().settings().filters().list(userId="me"))
    filt = r.get("filter", [])
    jprint({"count": len(filt), "filters": [
        {"id": f.get("id"), "criteria": f.get("criteria"), "action": f.get("action")}
        for f in filt]})


def cmd_gmail_vacation(a):
    if (a.on or a.off) and not a.confirm:
        # Like the other gates: a preview builds no client and reads no credential.
        jprint({"mode": "preview", "note": "nothing changed - add --confirm",
                "enable": bool(a.on), "subject": a.subject, "message": a.message})
        return
    svc = api("gmail").users().settings()
    if a.on or a.off:
        body = {"enableAutoReply": bool(a.on)}
        if a.subject:
            body["responseSubject"] = a.subject
        if a.message:
            body["responseBodyPlainText"] = a.message
        r = run(svc.updateVacation(userId="me", body=body))
        jprint({"updated": True, "enableAutoReply": r.get("enableAutoReply"),
                "responseSubject": r.get("responseSubject")})
        return
    r = run(svc.getVacation(userId="me"))
    jprint({"enableAutoReply": r.get("enableAutoReply"),
            "responseSubject": r.get("responseSubject"),
            "responseBodyPlainText": (r.get("responseBodyPlainText") or "")[:500],
            "restrictToContacts": r.get("restrictToContacts")})


def cmd_gmail_list(a):
    svc = api("gmail")
    res = run(
        svc.users().messages().list(userId="me", q=a.query, maxResults=a.max)
    )
    out = []
    for mid in [m["id"] for m in res.get("messages", [])]:
        m = run(
            svc.users()
            .messages()
            .get(
                userId="me",
                id=mid,
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            )
        )
        hdrs = {h["name"]: h["value"] for h in m.get("payload", {}).get("headers", [])}
        out.append(
            {
                "id": mid,
                "date": hdrs.get("Date"),
                "from": hdrs.get("From"),
                "subject": hdrs.get("Subject"),
                "snippet": m.get("snippet"),
            }
        )
    jprint({"count": len(out), "messages": out})


def _extract_bodies(payload):
    plain, html, atts = [], [], []

    def walk(p):
        mt = p.get("mimeType", "")
        fn = p.get("filename")
        data = (p.get("body") or {}).get("data")
        if fn:
            atts.append({"filename": fn, "mimeType": mt,
                         "size": (p.get("body") or {}).get("size"),
                         "attachmentId": (p.get("body") or {}).get("attachmentId")})
        if data:
            text = base64.urlsafe_b64decode(data + "===").decode("utf-8", "replace")
            if mt == "text/plain":
                plain.append(text)
            elif mt == "text/html":
                html.append(text)
        for sub in p.get("parts") or []:
            walk(sub)

    walk(payload)
    return "\n".join(plain), "\n".join(html), atts


def cmd_gmail_get(a):
    svc = api("gmail")
    m = run(svc.users().messages().get(userId="me", id=a.message_id, format="full"))
    payload = m.get("payload", {})
    hdrs = {h["name"]: h["value"] for h in payload.get("headers", [])}
    plain, html, atts = _extract_bodies(payload)
    jprint(
        {
            "id": m.get("id"),
            "threadId": m.get("threadId"),
            "labelIds": m.get("labelIds"),
            "from": hdrs.get("From"),
            "to": hdrs.get("To"),
            "cc": hdrs.get("Cc"),
            "date": hdrs.get("Date"),
            "subject": hdrs.get("Subject"),
            "text": plain or html,
            "attachments": atts,
        }
    )


def cmd_gmail_labels(a):
    r = run(api("gmail").users().labels().list(userId="me"))
    jprint(
        {
            "labels": [
                {"id": l.get("id"), "name": l.get("name"), "type": l.get("type")}
                for l in r.get("labels", [])
            ]
        }
    )


def _build_raw(to, subject, body, cc=None):
    m = EmailMessage()
    m["To"] = to
    if cc:
        m["Cc"] = cc
    m["Subject"] = subject
    m.set_content(body)
    return base64.urlsafe_b64encode(m.as_bytes()).decode()


def cmd_gmail_send(a):
    raw = _build_raw(a.to, a.subject, a.body, a.cc)
    if not a.confirm:
        jprint(
            {
                "mode": "preview",
                "note": "nothing sent - add --confirm to actually send",
                "to": a.to,
                "cc": a.cc,
                "subject": a.subject,
            }
        )
        return
    res = run(api("gmail").users().messages().send(userId="me", body={"raw": raw}))
    jprint({"sent": True, "id": res.get("id"), "threadId": res.get("threadId")})


def cmd_gmail_draft(a):
    raw = _build_raw(a.to, a.subject, a.body, a.cc)
    res = run(
        api("gmail").users().drafts().create(userId="me", body={"message": {"raw": raw}})
    )
    jprint({"draft": True, "id": res.get("id"), "message": (res.get("message") or {}).get("id")})


# ---------------------------------------------------------------------------
# drive
# ---------------------------------------------------------------------------
DRIVE_FIELDS = "nextPageToken, files(id,name,mimeType,size,modifiedTime,webViewLink)"
EXPORT_MAP = {
    "application/vnd.google-apps.document": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.google-apps.spreadsheet": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.google-apps.presentation": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.google-apps.drawing": "image/png",
}


def cmd_drive_info(a):
    r = run(
        api("drive")
        .files()
        .get(fileId=a.file_id,
             fields="id,name,mimeType,size,parents,webViewLink,modifiedTime,owners,trashed,shared")
    )
    jprint(r)


def cmd_drive_move(a):
    cur = run(api("drive").files().get(fileId=a.file_id, fields="id,name,parents"))
    parents = cur.get("parents") or []
    if a.to_folder in parents:
        jprint({"moved": False, "note": "already in that folder", "id": a.file_id, "name": cur.get("name")})
        return
    r = run(
        api("drive")
        .files()
        .update(fileId=a.file_id, addParents=a.to_folder,
                removeParents=",".join(parents) or None,
                fields="id,name,parents,webViewLink")
    )
    jprint({"moved": True, "id": r.get("id"), "name": r.get("name"), "parents": r.get("parents")})


def cmd_drive_cp(a):
    body = {}
    if a.name:
        body["name"] = a.name
    if a.parent:
        body["parents"] = [a.parent]
    r = run(api("drive").files().copy(fileId=a.file_id, body=body, fields="id,name,webViewLink"))
    jprint({"copied": True, "id": r.get("id"), "name": r.get("name"), "link": r.get("webViewLink")})


def cmd_drive_rename(a):
    r = run(api("drive").files().update(fileId=a.file_id, body={"name": a.name}, fields="id,name"))
    jprint({"renamed": True, "id": r.get("id"), "name": r.get("name")})


def cmd_drive_share(a):
    if not a.anyone and not a.user:
        die("pass --user someone@example.com or --anyone (link sharing)")
    if a.anyone and not a.confirm:
        # Anyone-with-link makes the file public, so it takes the same preview
        # gate as the other exposing or destructive writes.
        jprint({"mode": "preview", "note": "nothing shared - add --confirm to make this file readable by anyone with the link",
                "file_id": a.file_id, "with": "anyone-with-link", "role": a.role})
        return
    if not a.anyone and not a.confirm:
        # --user gives a named person access and, unless --quiet, Google emails
        # them: a share and a send, so it previews like gmail send (R13-Q-D1).
        jprint({"mode": "preview",
                "note": "nothing shared - add --confirm to give %s %s access%s" % (
                    a.user, a.role, "" if a.quiet else " (Google emails them)"),
                "file_id": a.file_id, "with": a.user, "role": a.role, "notify": not a.quiet})
        return
    svc = api("drive")
    if a.anyone:
        body = {"type": "anyone", "role": a.role}
        r = run(svc.permissions().create(fileId=a.file_id, body=body,
                                         fields="id,role,type"))
        jprint({"shared": True, "permissionId": r.get("id"), "with": "anyone-with-link",
                "role": r.get("role")})
        return
    body = {"type": "user", "role": a.role, "emailAddress": a.user}
    r = run(
        svc.permissions()
        .create(fileId=a.file_id, body=body, sendNotificationEmail=(not a.quiet),
                fields="id,role,type,emailAddress")
    )
    jprint({"shared": True, "permissionId": r.get("id"), "with": r.get("emailAddress"),
            "role": r.get("role"), "notified": not a.quiet})


def cmd_drive_perms(a):
    r = run(
        api("drive")
        .permissions()
        .list(fileId=a.file_id, fields="permissions(id,type,role,emailAddress,displayName)")
    )
    jprint({"permissions": r.get("permissions", [])})


def cmd_drive_unshare(a):
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing changed - add --confirm to revoke this permission",
                "file_id": a.file_id, "permission_id": a.permission_id})
        return
    run(api("drive").permissions().delete(fileId=a.file_id, permissionId=a.permission_id))
    jprint({"revoked": True, "file_id": a.file_id, "permission_id": a.permission_id})


def cmd_drive_about(a):
    jprint(run(api("drive").about().get(fields="user,storageQuota")))


def cmd_drive_ls(a):
    params = dict(pageSize=a.max, fields=DRIVE_FIELDS, orderBy="modifiedTime desc")
    if a.query:
        params["q"] = a.query
    if a.page:
        params["pageToken"] = a.page
    r = run(api("drive").files().list(**params))
    jprint({"files": r.get("files", []), "nextPageToken": r.get("nextPageToken")})


def cmd_drive_download(a):
    # Validate the flags before anything else: a bad --format must fail without
    # touching the API or leaving a partial file behind.
    if a.format and a.mime:
        die("pass either --format or --mime, not both")
    if a.format:
        fmt = a.format.lower().lstrip(".")
        if fmt not in FORMAT_MIME:
            die("unknown format %r (choose %s)" % (a.format, ", ".join(sorted(FORMAT_MIME))))
        a.format = fmt
    svc = api("drive")
    meta = run(svc.files().get(fileId=a.file_id, fields="id,name,mimeType"))
    if a.out:
        out = a.out
    else:
        name = (meta.get("name") or a.file_id).replace("/", "_").replace("\\", "_").strip() or a.file_id
        if name.startswith("."):
            name = "_" + name  # a shared file named .zshrc must not land on a dotfile
        if a.format and not os.path.splitext(name)[1]:
            name = "%s.%s" % (name, a.format.lower().lstrip("."))
        out = os.path.join(os.getcwd(), name)
        if os.path.exists(out):
            die("%s already exists: pass --out PATH to choose where to save it" % out)
    from googleapiclient.http import MediaIoBaseDownload

    if meta["mimeType"].startswith("application/vnd.google-apps"):
        if a.format:
            mime = FORMAT_MIME[a.format]
        else:
            mime = a.mime or EXPORT_MAP.get(meta["mimeType"], "application/pdf")
        req = svc.files().export_media(fileId=a.file_id, mimeType=mime)
    else:
        req = svc.files().get_media(fileId=a.file_id)
    tmp = "%s.part-%d" % (out, os.getpid())
    try:
        with open(tmp, "wb") as fh:
            dl = MediaIoBaseDownload(fh, req)
            done = False
            while not done:
                _st, done = dl.next_chunk()
        os.replace(tmp, out)  # an existing file is replaced only by a complete download
    except Exception as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        die(clean_error(e))
    jprint(
        {
            "saved": os.path.abspath(out),
            "bytes": os.path.getsize(out),
            "mimeType": meta["mimeType"],
        }
    )


def cmd_drive_upload(a):
    from googleapiclient.http import MediaFileUpload

    path = os.path.expanduser(a.path)
    if not os.path.isfile(path):
        die("file not found: %s" % path)
    media = MediaFileUpload(path, mimetype=a.mime, resumable=False)
    body = {"name": a.name or os.path.basename(path)}
    if a.parent:
        body["parents"] = [a.parent]
    r = run(
        api("drive")
        .files()
        .create(body=body, media_body=media, fields="id,name,webViewLink")
    )
    jprint(r)


def cmd_drive_mkdir(a):
    body = {"name": a.name, "mimeType": "application/vnd.google-apps.folder"}
    if a.parent:
        body["parents"] = [a.parent]
    r = run(api("drive").files().create(body=body, fields="id,name,webViewLink"))
    jprint(r)


def cmd_drive_trash(a):
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing changed - add --confirm to move to trash", "file_id": a.file_id})
        return
    r = run(api("drive").files().update(fileId=a.file_id, body={"trashed": True}, fields="id,name,trashed"))
    jprint({"trashed": True, "id": r.get("id"), "name": r.get("name")})


def cmd_drive_untrash(a):
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing changed - add --confirm to restore from trash",
                "file_id": a.file_id})
        return
    r = run(api("drive").files().update(fileId=a.file_id, body={"trashed": False},
                                        fields="id,name,trashed"))
    jprint({"trashed": False, "restored": True, "id": r.get("id"), "name": r.get("name")})


FORMAT_MIME = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "txt": "text/plain",
    "md": "text/markdown",
    "html": "text/html",
}


def cmd_drive_revisions(a):
    # Revisions and comments only exist in the Drive v2 surface (v3 dropped them).
    r = run(api("drive", "v2").revisions().list(
        fileId=a.file_id,
        fields="items(id,modifiedDate,fileSize,lastModifyingUser(displayName))"))
    out = [{"id": rev.get("id"), "modifiedTime": rev.get("modifiedDate"),
            "by": (rev.get("lastModifyingUser") or {}).get("displayName"),
            "size": rev.get("fileSize")} for rev in r.get("items", [])]
    jprint({"file_id": a.file_id, "api": "drive/v2", "count": len(out), "revisions": out})


def cmd_drive_comments(a):
    r = run(api("drive", "v2").comments().list(
        fileId=a.file_id,
        fields="items(commentId,content,author(displayName),createdDate,status)"))
    out = [{"id": c.get("commentId"), "content": (c.get("content") or "")[:500],
            "by": (c.get("author") or {}).get("displayName"),
            "createdTime": c.get("createdDate"),
            "resolved": (c.get("status") or "") == "resolved"}
           for c in r.get("items", [])]
    jprint({"file_id": a.file_id, "api": "drive/v2", "count": len(out), "comments": out})


def cmd_drive_update(a):
    """Replace a file's bytes in place: same id, link and permissions."""
    path = os.path.expanduser(a.path)
    if not os.path.isfile(path):
        die("no such file: %s" % path)
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing sent - add --confirm to replace the content",
                "file_id": a.file_id, "path": os.path.abspath(path),
                "bytes": os.path.getsize(path)})
        return
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(path, mimetype=a.mime or "application/octet-stream", resumable=False)
    r = run(api("drive").files().update(fileId=a.file_id, media_body=media,
                                        fields="id,name,modifiedTime,size"))
    jprint({"updated": True, "id": r.get("id"), "name": r.get("name"),
            "modifiedTime": r.get("modifiedTime"), "size": r.get("size")})


# ---------------------------------------------------------------------------
# calendar
# ---------------------------------------------------------------------------
def _when(s):
    if len(s) == 10:
        return {"date": s}
    try:
        return {"dateTime": datetime.fromisoformat(s).isoformat()}
    except Exception:
        die("invalid datetime: %s (use 2026-09-17T10:00:00+02:00 or 2026-09-17)" % s)


def cmd_cal_get(a):
    r = run(api("calendar", "v3").events().get(calendarId=a.calendar, eventId=a.event_id))
    keep = ("id", "summary", "description", "location", "start", "end", "status",
            "attendees", "recurrence", "htmlLink")
    jprint({k: r.get(k) for k in keep})


def cmd_cal_update(a):
    body = {}
    if a.summary:
        body["summary"] = a.summary
    if a.location:
        body["location"] = a.location
    if a.description:
        body["description"] = a.description
    if a.start:
        body["start"] = _when(a.start)
    if a.end:
        body["end"] = _when(a.end)
    if a.attendees:
        body["attendees"] = [{"email": e.strip()} for e in a.attendees.split(",") if e.strip()]
    if not body:
        die("nothing to update: pass --summary/--start/--end/--location/--description/--attendees")
    if (a.attendees or a.notify != "none") and not a.confirm:
        # sendUpdates=all/externalOnly emails the event's attendees, and
        # --attendees invites new people: both reach another person (R13-Q-D1).
        jprint({"mode": "preview",
                "note": "nothing changed - add --confirm to update this event%s" % (
                    "" if a.notify == "none" else " and email its attendees (notify=%s)" % a.notify),
                "event_id": a.event_id, "calendar": a.calendar, "changes": body, "notify": a.notify})
        return
    r = run(api("calendar", "v3").events().patch(calendarId=a.calendar, eventId=a.event_id,
                                                 body=body, sendUpdates=a.notify))
    jprint({"updated": True, "id": r.get("id"), "summary": r.get("summary"),
            "start": r.get("start"), "htmlLink": r.get("htmlLink")})


def cmd_cal_quick(a):
    r = run(api("calendar", "v3").events().quickAdd(calendarId=a.calendar, text=a.text,
                                                    sendUpdates=a.notify))
    jprint({"created": True, "id": r.get("id"), "summary": r.get("summary"),
            "start": r.get("start"), "htmlLink": r.get("htmlLink")})


def cmd_cal_create_calendar(a):
    body = {"summary": a.title}
    if a.description:
        body["description"] = a.description
    r = run(api("calendar", "v3").calendars().insert(body=body))
    jprint({"created": True, "id": r.get("id"), "summary": r.get("summary")})


def cmd_cal_acl(a):
    r = run(api("calendar", "v3").acl().list(calendarId=a.calendar_id))
    jprint({"calendar": a.calendar_id,
            "rules": [{"id": x.get("id"), "role": x.get("role"),
                       "type": (x.get("scope") or {}).get("type"),
                       "value": (x.get("scope") or {}).get("value")}
                      for x in r.get("items", [])]})


def cmd_cal_calendars(a):
    r = run(
        api("calendar", "v3")
        .calendarList()
        .list(maxResults=100, fields="items(id,summary,primary,accessRole)")
    )
    jprint({"calendars": r.get("items", [])})


def cmd_cal_events(a):
    now = datetime.now(timezone.utc)
    tmax = now + timedelta(days=a.days)
    r = run(
        api("calendar", "v3")
        .events()
        .list(
            calendarId=a.calendar,
            timeMin=now.isoformat(),
            timeMax=tmax.isoformat(),
            singleEvents=True,
            orderBy="startTime",
            maxResults=a.max,
            fields="items(id,summary,start,end,location,attendees,htmlLink)",
        )
    )
    jprint({"count": len(r.get("items", [])), "events": r.get("items", [])})


def cmd_cal_create(a):
    body = {"summary": a.summary, "start": _when(a.start), "end": _when(a.end)}
    if a.description:
        body["description"] = a.description
    if a.location:
        body["location"] = a.location
    if a.attendees:
        body["attendees"] = [
            {"email": e.strip()} for e in a.attendees.split(",") if e.strip()
        ]
    notify = a.notify or ("all" if a.attendees else "none")
    if body.get("attendees") and not a.confirm:
        # Attendees get the event on their calendar and, unless --notify none,
        # an invitation email: a send to another person (R13-Q-D1).
        jprint({"mode": "preview",
                "note": "nothing created - add --confirm to create this event with %d attendee(s)%s" % (
                    len(body["attendees"]), "" if notify == "none" else " and email them (notify=%s)" % notify),
                "calendar": a.calendar, "event": body, "notify": notify})
        return
    r = run(api("calendar", "v3").events().insert(calendarId=a.calendar, body=body,
                                                  sendUpdates=notify))
    jprint(
        {
            "created": True,
            "id": r.get("id"),
            "status": r.get("status"),
            "htmlLink": r.get("htmlLink"),
        }
    )


def cmd_cal_delete(a):
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing changed - add --confirm to delete", "event_id": a.event_id})
        return
    run(api("calendar", "v3").events().delete(calendarId=a.calendar, eventId=a.event_id))
    jprint({"deleted": True, "event_id": a.event_id})


# ---------------------------------------------------------------------------
# tasks
# ---------------------------------------------------------------------------
def _resolve_tasklist(tid):
    if tid != "@default":
        return tid
    tls = run(api("tasks").tasklists().list(maxResults=1, fields="items(id,title)"))
    items = tls.get("items", [])
    if not items:
        die("no task lists found")
    return items[0]["id"]


def cmd_tasks_edit(a):
    tid = _resolve_tasklist(a.list_id)
    body = {}
    if a.title:
        body["title"] = a.title
    if a.notes is not None:
        body["notes"] = a.notes
    if a.due:
        body["due"] = a.due if len(a.due) > 10 else a.due + "T00:00:00.000Z"
    if a.status:
        body["status"] = a.status
    if not body:
        die("nothing to edit: pass --title/--notes/--due/--status")
    r = run(api("tasks").tasks().patch(tasklist=tid, task=a.task_id, body=body))
    jprint({"updated": True, "id": r.get("id"), "title": r.get("title"),
            "status": r.get("status"), "due": r.get("due")})


def cmd_tasks_lists(a):
    r = run(api("tasks").tasklists().list(maxResults=50))
    jprint({"tasklists": r.get("items", [])})


def cmd_tasks_list(a):
    tid = _resolve_tasklist(a.list_id)
    r = run(
        api("tasks")
        .tasks()
        .list(tasklist=tid, maxResults=a.max, showCompleted=bool(a.all), showHidden=True)
    )
    jprint(
        {
            "tasklist": tid,
            "count": len(r.get("items", [])),
            "tasks": [
                {
                    "id": t.get("id"),
                    "title": t.get("title"),
                    "status": t.get("status"),
                    "due": t.get("due"),
                    "notes": t.get("notes"),
                }
                for t in r.get("items", [])
            ],
        }
    )


def cmd_tasks_add(a):
    tid = _resolve_tasklist(a.list_id)
    body = {"title": a.title}
    if a.notes:
        body["notes"] = a.notes
    if a.due:
        body["due"] = a.due if len(a.due) > 10 else a.due + "T00:00:00.000Z"
    r = run(api("tasks").tasks().insert(tasklist=tid, body=body))
    jprint({"added": True, "id": r.get("id"), "title": r.get("title"), "due": r.get("due")})


def cmd_tasks_done(a):
    tid = _resolve_tasklist(a.list_id)
    r = run(
        api("tasks")
        .tasks()
        .patch(tasklist=tid, task=a.task_id, body={"status": "completed"})
    )
    jprint({"completed": True, "id": r.get("id"), "title": r.get("title")})


# ---------------------------------------------------------------------------
# docs / sheets / slides
# ---------------------------------------------------------------------------
def _doc_text(doc):
    out = []
    for el in doc.get("body", {}).get("content", []):
        para = el.get("paragraph")
        if not para:
            continue
        for e in para.get("elements", []):
            t = (e.get("textRun") or {}).get("content")
            if t:
                out.append(t)
    return "".join(out)


def cmd_docs_get(a):
    d = run(api("docs").documents().get(documentId=a.doc_id))
    jprint(
        {
            "title": d.get("title"),
            "documentId": a.doc_id,
            "revisionId": d.get("revisionId"),
            "text": _doc_text(d),
        }
    )


def cmd_docs_create(a):
    d = run(api("docs").documents().create(body={"title": a.title}))
    did = d["documentId"]
    if a.text:
        run(
            api("docs")
            .documents()
            .batchUpdate(
                documentId=did,
                body={"requests": [{"insertText": {"location": {"index": 1}, "text": a.text}}]},
            )
        )
    jprint(
        {
            "created": True,
            "documentId": did,
            "link": "https://docs.google.com/document/d/%s/edit" % did,
        }
    )


def cmd_docs_append(a):
    svc = api("docs")
    d = run(svc.documents().get(documentId=a.doc_id))
    content = d.get("body", {}).get("content", [])
    end = content[-1]["endIndex"] - 1 if content else 1
    run(
        svc.documents().batchUpdate(
            documentId=a.doc_id,
            body={"requests": [{"insertText": {"location": {"index": end}, "text": "\n" + a.text}}]},
        )
    )
    jprint({"appended": True, "documentId": a.doc_id})


def cmd_sheets_create(a):
    s = run(api("sheets", "v4").spreadsheets().create(body={"properties": {"title": a.title}}))
    sid = s["spreadsheetId"]
    jprint({"created": True, "spreadsheetId": sid,
            "link": "https://docs.google.com/spreadsheets/d/%s/edit" % sid})


def cmd_sheets_tabs(a):
    r = run(api("sheets", "v4").spreadsheets().get(
        spreadsheetId=a.sheet_id, fields="properties,sheets.properties"))
    jprint({"title": (r.get("properties") or {}).get("title"),
            "tabs": [s.get("properties") for s in r.get("sheets", [])]})


def cmd_sheets_add_tab(a):
    r = run(api("sheets", "v4").spreadsheets().batchUpdate(
        spreadsheetId=a.sheet_id,
        body={"requests": [{"addSheet": {"properties": {"title": a.title}}}]}))
    props = (((r.get("replies") or [{}])[0].get("addSheet") or {}).get("properties") or {})
    jprint({"added": True, "title": props.get("title"), "sheetId": props.get("sheetId")})


def cmd_sheets_rename_tab(a):
    svc = api("sheets", "v4")
    r = run(svc.spreadsheets().get(spreadsheetId=a.sheet_id, fields="sheets.properties"))
    target = None
    for s in r.get("sheets", []):
        pr = s.get("properties") or {}
        if pr.get("title") == a.old_title or str(pr.get("sheetId")) == str(a.old_title):
            target = pr
    if target is None:
        die("tab not found: %s (see: gapi sheets tabs SHEET_ID)" % a.old_title)
    run(svc.spreadsheets().batchUpdate(
        spreadsheetId=a.sheet_id,
        body={"requests": [{"updateSheetProperties": {
            "properties": {"sheetId": target["sheetId"], "title": a.new_title},
            "fields": "title"}}]}))
    jprint({"renamed": True, "sheetId": target["sheetId"],
            "from": target.get("title"), "to": a.new_title})


def cmd_sheets_get(a):
    rng = a.range or "A1:Z100"
    r = run(
        api("sheets", "v4")
        .spreadsheets()
        .values()
        .get(spreadsheetId=a.sheet_id, range=rng)
    )
    jprint({"range": r.get("range"), "values": r.get("values", [])})


def cmd_sheets_update(a):
    vals = _json_arg(a.values_json, "--values")
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing written - add --confirm", "range": a.range, "values": vals})
        return
    r = run(
        api("sheets", "v4")
        .spreadsheets()
        .values()
        .update(
            spreadsheetId=a.sheet_id,
            range=a.range,
            valueInputOption="USER_ENTERED",
            body={"values": vals},
        )
    )
    jprint({"updated": True, "updatedRange": r.get("updatedRange"), "updatedCells": r.get("updatedCells")})


def cmd_sheets_append(a):
    vals = _json_arg(a.values_json, "--values")
    r = run(
        api("sheets", "v4")
        .spreadsheets()
        .values()
        .append(
            spreadsheetId=a.sheet_id,
            range=a.range,
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": vals},
        )
    )
    jprint({"appended": True, "updates": r.get("updates", {}).get("updatedRange")})


def cmd_slides_create(a):
    p = run(api("slides").presentations().create(body={"title": a.title}))
    pid = p["presentationId"]
    jprint({"created": True, "presentationId": pid,
            "link": "https://docs.google.com/presentation/d/%s/edit" % pid})


def cmd_slides_add_slide(a):
    svc = api("slides")
    req = {"createSlide": {"slideLayoutReference": {"predefinedLayout": a.layout}}}
    if a.index is not None:
        req["createSlide"]["insertionIndex"] = a.index
    r = run(svc.presentations().batchUpdate(presentationId=a.pres_id,
                                            body={"requests": [req]}))
    sid = (((r.get("replies") or [{}])[0].get("createSlide") or {}).get("objectId"))
    out = {"added": True, "slideId": sid, "presentationId": a.pres_id}
    if a.title:
        pres = run(svc.presentations().get(presentationId=a.pres_id))
        ph = None
        for s in pres.get("slides", []):
            if s.get("objectId") == sid:
                for el in s.get("pageElements", []):
                    shape = el.get("shape") or {}
                    if (shape.get("placeholder") or {}).get("type") in ("TITLE", "CENTERED_TITLE"):
                        ph = el.get("objectId")
        if ph:
            run(svc.presentations().batchUpdate(presentationId=a.pres_id, body={"requests": [
                {"insertText": {"objectId": ph, "text": a.title}}]}))
            out["title"] = a.title
        else:
            out["title"] = None
            out["note"] = "layout has no title placeholder; text not inserted"
    jprint(out)


def cmd_slides_replace(a):
    r = run(api("slides").presentations().batchUpdate(presentationId=a.pres_id, body={"requests": [
        {"replaceAllText": {"containsText": {"text": a.find, "matchCase": bool(a.match_case)},
                            "replaceText": a.replace}}]}))
    n = (((r.get("replies") or [{}])[0].get("replaceAllText") or {}).get("occurrencesChanged"))
    jprint({"replacements": n, "find": a.find, "replace": a.replace})


def cmd_slides_thumb(a):
    r = run(api("slides").presentations().pages().getThumbnail(
        presentationId=a.pres_id, pageObjectId=a.slide_id,
        thumbnailProperties_mimeType="PNG", thumbnailProperties_thumbnailSize=a.size))
    jprint({"contentUrl": r.get("contentUrl"), "width": r.get("width"), "height": r.get("height")})


def cmd_slides_get(a):
    p = run(api("slides").presentations().get(presentationId=a.pres_id))
    slides = []
    for i, s in enumerate(p.get("slides", []), 1):
        texts = []
        for el in s.get("pageElements", []):
            shape = el.get("shape")
            if shape:
                for te in (shape.get("text") or {}).get("textElements", []):
                    tr = te.get("textRun") or {}
                    if tr.get("content"):
                        texts.append(tr["content"])
        slides.append({"slide": i, "text": "".join(texts).strip()})
    jprint({"title": p.get("title"), "presentationId": a.pres_id, "slides": slides})


# ---------------------------------------------------------------------------
# contacts / forms / youtube
# ---------------------------------------------------------------------------
def _yt_items(response, label):
    """Validate list responses before callers inspect item fields."""
    if not isinstance(response, dict):
        die(f"{label} returned an invalid response; refusing to infer account state")
    items = response.get("items", [])
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        die(f"{label} returned malformed items; refusing to infer account state")
    return items


def _yt_resource(response, label):
    if not isinstance(response, dict):
        die(f"{label} returned an invalid resource; verify current state before retrying")
    return response


def _yt_mine_channels(svc=None, *, limit=1000):
    svc = svc or api("youtube", "v3")
    out, page, truncated, pages = [], None, False, 0
    while len(out) < limit and pages < YT_MAX_LIST_PAGES:
        pages += 1
        remaining = limit - len(out)
        page_limit = min(50, remaining)
        r = run(svc.channels().list(part="id,snippet", mine=True,
                                   maxResults=page_limit, pageToken=page))
        raw = _yt_items(r, "owned channel lookup")
        if len(raw) > page_limit:
            return out, True
        if any(not isinstance(it.get("snippet", {}), dict) for it in raw):
            return out, True
        out.extend({"id": it.get("id"), "title": (it.get("snippet") or {}).get("title")}
                   for it in raw if it.get("id"))
        page = r.get("nextPageToken")
        if not page or truncated:
            return out, bool(page) or truncated
    return out, bool(page) or truncated


def _yt_owner_channel(a, svc=None, *, require_single_active=False):
    channels, incomplete = _yt_mine_channels(svc)
    if incomplete:
        die("owned channel list is incomplete; refusing to guess the selected account")
    if require_single_active and len(channels) != 1:
        die("this YouTube write is only supported when the OAuth grant exposes exactly one channel")
    requested = getattr(a, "channel_id", None)
    if requested:
        current = next((c for c in channels if c["id"] == requested), None)
        if current is None:
            die("account mismatch: selected channel is not owned by the currently authorized YouTube account")
        return current
    if len(channels) != 1:
        die("select one owned channel explicitly with --channel-id; current account channels: " +
            json.dumps(channels, ensure_ascii=False))
    return channels[0]


YT_REVIEW_TTL_SECONDS = 15 * 60
YT_MAX_LIST_PAGES = 20
YT_REVIEW_STATE_PATH = Path.home() / ".local" / "state" / "kirocrew" / "youtube-review-used.json"
YT_REVIEW_CLOCK_SKEW_SECONDS = 30
YT_REVIEW_LEDGER_VERSION = 2


def _yt_state_directory_fd(directory):
    """Open/create the review-state directory without following path symlinks."""
    directory = Path(directory).absolute()
    home = Path.home().absolute()
    temp = Path(tempfile.gettempdir()).absolute()
    anchor = None
    relative = None
    try:
        relative = directory.relative_to(home)
        anchor = home.resolve(strict=True)
    except ValueError:
        try:
            relative = directory.relative_to(temp)
            anchor = temp.resolve(strict=True)
        except ValueError:
            die("YouTube review-token state must be under the home or temporary directory")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(anchor), flags)
    try:
        if os.fstat(fd).st_uid != os.geteuid():
            die("YouTube review-token state anchor has unexpected ownership")
        for component in relative.parts:
            if component in ("", ".", ".."):
                die("YouTube review-token state path is unsafe")
            try:
                child = os.open(component, flags, dir_fd=fd)
            except FileNotFoundError:
                os.mkdir(component, 0o700, dir_fd=fd)
                os.fsync(fd)
                child = os.open(component, flags, dir_fd=fd)
            info = os.fstat(child)
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid():
                os.close(child)
                die("YouTube review-token state path is unsafe")
            os.close(fd)
            fd = child
        os.fchmod(fd, 0o700)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _yt_open_state_directory(directory):
    try:
        return _yt_state_directory_fd(directory)
    except OSError:
        die("YouTube review-token state directory is unsafe; refusing the write")


def _yt_review_secret(dir_fd, *, create=True):
    """Read or create the private HMAC key used to authenticate review previews."""
    name = Path(YT_REVIEW_STATE_PATH).name + ".key"
    flags = getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(name, os.O_RDONLY | flags, dir_fd=dir_fd)
    except FileNotFoundError:
        if not create:
            return None
        try:
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | flags,
                         0o600, dir_fd=dir_fd)
        except FileExistsError:
            fd = os.open(name, os.O_RDONLY | flags, dir_fd=dir_fd)
        else:
            try:
                os.fchmod(fd, 0o600)
                os.write(fd, secrets.token_bytes(32))
                os.fsync(fd)
            finally:
                os.close(fd)
            os.fsync(dir_fd)
            fd = os.open(name, os.O_RDONLY | flags, dir_fd=dir_fd)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.geteuid() or info.st_size != 32):
            die("YouTube review-token secret is unsafe; refusing the write")
        os.fchmod(fd, 0o600)
        key = os.read(fd, 33)
        if len(key) != 32:
            die("YouTube review-token secret is invalid; refusing the write")
        return key
    finally:
        os.close(fd)


def _yt_canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _yt_operation_fingerprint(account_id, action, target, current, proposed):
    payload = _yt_canonical_json({"account_id": account_id, "action": action, "target": target,
                                  "current": current, "proposed": proposed})
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _yt_now_issued_at():
    return int(datetime.now(timezone.utc).timestamp() * 1_000_000)


def _yt_review_token(account_id, action, target, current, proposed, *, issued_at=None):
    issued_at = int(issued_at if issued_at is not None else _yt_now_issued_at())
    payload = _yt_canonical_json({"account_id": account_id, "action": action, "target": target,
                                  "current": current, "proposed": proposed, "issued_at": issued_at})
    dir_fd = _yt_open_state_directory(Path(YT_REVIEW_STATE_PATH).parent)
    try:
        key = _yt_review_secret(dir_fd)
    finally:
        os.close(dir_fd)
    digest = hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{issued_at}.{digest}"


def _yt_review_issue_time(token):
    if not isinstance(token, str) or token.count(".") != 1:
        return None
    issued_text, digest = token.split(".", 1)
    if (len(issued_text) != 16 or any(char not in "0123456789" for char in issued_text)
            or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest)):
        return None
    issued_at = int(issued_text)
    now = _yt_now_issued_at()
    if issued_at > now + 30_000_000 or issued_at < now - YT_REVIEW_TTL_SECONDS * 1_000_000:
        return None
    return issued_at


def _yt_preview_payload(*, account, action, target, current, proposed):
    issued_at = _yt_now_issued_at()
    token = _yt_review_token(account.get("id") if account else None, action, target,
                             current, proposed, issued_at=issued_at)
    expires_at = datetime.fromtimestamp(issued_at / 1_000_000 + YT_REVIEW_TTL_SECONDS, timezone.utc)
    return {"mode": "preview", "action": action,
            "account": {"channelId": account.get("id"), "channelTitle": account.get("title")} if account else None,
            "target": target, "current": current, "proposed": proposed,
            "reviewToken": token, "reviewTokenExpiresAt": expires_at.isoformat().replace("+00:00", "Z"),
            "note": "Nothing changed. Review this exact state before applying."}


def _yt_consume_review_token(token, effect_fingerprint=None):
    """Atomically record a short-lived preview token as consumed exactly once."""
    if (not isinstance(token, str) or (effect_fingerprint is not None and
            (not isinstance(effect_fingerprint, str) or len(effect_fingerprint) != 64
             or any(char not in "0123456789abcdef" for char in effect_fingerprint)))):
        return False
    path = Path(YT_REVIEW_STATE_PATH)
    dir_fd = lock_fd = state_fd = temp_fd = None
    temp_name = None
    try:
        dir_fd = _yt_open_state_directory(path.parent)
        if not stat.S_ISDIR(os.fstat(dir_fd).st_mode):
            die("YouTube review-token state directory is unsafe; refusing the write")
        safe_flags = getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        try:
            lock_fd = os.open(path.name + ".lock", os.O_CREAT | os.O_RDWR | safe_flags,
                              0o600, dir_fd=dir_fd)
        except FileNotFoundError:
            # A bounded retry covers transient directory replacement races; the
            # freshly opened path is still walked with O_NOFOLLOW.
            os.close(dir_fd)
            dir_fd = _yt_open_state_directory(path.parent)
            lock_fd = os.open(path.name + ".lock", os.O_CREAT | os.O_RDWR | safe_flags,
                              0o600, dir_fd=dir_fd)
        lock_info = os.fstat(lock_fd)
        if (not stat.S_ISREG(lock_info.st_mode) or lock_info.st_nlink != 1
                or lock_info.st_uid != os.geteuid()):
            die("YouTube review-token lock is unsafe; refusing the write")
        os.fchmod(lock_fd, 0o600)
        lock_file = os.fdopen(lock_fd, "r+b", closefd=True)
        lock_fd = None
        with lock_file:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            used, effects, high_water = {}, {}, 0
            try:
                state_fd = os.open(path.name, os.O_RDONLY | safe_flags, dir_fd=dir_fd)
            except FileNotFoundError:
                state_fd = None
            if state_fd is not None:
                state_info = os.fstat(state_fd)
                if (not stat.S_ISREG(state_info.st_mode) or state_info.st_nlink != 1
                        or state_info.st_uid != os.geteuid()):
                    die("YouTube review-token state file is unsafe; refusing the write")
                if os.fstat(state_fd).st_size > 1_048_576:
                    die("YouTube review-token state is too large; refusing the write")
                os.fchmod(state_fd, 0o600)
                state_file = os.fdopen(state_fd, "r", encoding="utf-8")
                state_fd = None
                def no_duplicate_keys(pairs):
                    result = {}
                    for key, value in pairs:
                        if key in result:
                            raise ValueError("duplicate JSON member")
                        result[key] = value
                    return result
                with state_file:
                    state = json.load(state_file, object_pairs_hook=no_duplicate_keys)
                if not isinstance(state, dict) or type(state.get("version")) is not int:
                    die("YouTube review-token state is invalid; refusing the write")
                if state.get("version") == 1 and set(state) == {"version", "used"}:
                    used, effects, high_water = state.get("used"), {}, 0
                elif (state.get("version") == YT_REVIEW_LEDGER_VERSION
                      and set(state) == {"version", "used", "effects", "high_water"}):
                    used, effects, high_water = state.get("used"), state.get("effects"), state.get("high_water")
                else:
                    die("YouTube review-token state is invalid; refusing the write")
                if (not isinstance(used, dict) or not isinstance(effects, dict)
                        or type(high_water) is not int or high_water < 0):
                    die("YouTube review-token state is invalid; refusing the write")
                for mapping in (used, effects):
                    for key, expiry in mapping.items():
                        if (not isinstance(key, str) or len(key) != 64
                                or any(char not in "0123456789abcdef" for char in key)
                                or type(expiry) is not int or expiry < 0):
                            die("YouTube review-token state is invalid; refusing the write")
                if state.get("version") == 1:
                    used = dict(used)
                    effects = {}
                elif high_water > int(datetime.now(timezone.utc).timestamp()) + YT_REVIEW_CLOCK_SKEW_SECONDS:
                    die("system clock moved backwards past the review-token safety window; refusing the write")
            now = int(datetime.now(timezone.utc).timestamp())
            if high_water > now + YT_REVIEW_CLOCK_SKEW_SECONDS:
                die("system clock moved backwards past the review-token safety window; refusing the write")
            effective_now = max(now, high_water)
            used = {key: expiry for key, expiry in used.items() if expiry >= effective_now}
            effects = {key: expiry for key, expiry in effects.items() if expiry >= effective_now}
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
            if digest in used or (effect_fingerprint and effect_fingerprint in effects):
                return False
            issued_at = _yt_review_issue_time(token)
            if (issued_at is None or issued_at // 1_000_000 < effective_now - YT_REVIEW_TTL_SECONDS
                    or issued_at // 1_000_000 > effective_now + YT_REVIEW_CLOCK_SKEW_SECONDS):
                return False
            retention = issued_at // 1_000_000 + YT_REVIEW_TTL_SECONDS + 60
            used[digest] = retention
            if effect_fingerprint:
                effects[effect_fingerprint] = retention
            high_water = max(high_water, now)
            payload = json.dumps({"version": YT_REVIEW_LEDGER_VERSION, "used": used,
                                  "effects": effects, "high_water": high_water}, sort_keys=True,
                                 separators=(",", ":"))
            temp_name = f".{path.name}.{os.getpid()}.{secrets.token_hex(8)}.tmp"
            temp_fd = os.open(temp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | safe_flags,
                              0o600, dir_fd=dir_fd)
            try:
                temp_info = os.fstat(temp_fd)
                if (not stat.S_ISREG(temp_info.st_mode) or temp_info.st_nlink != 1
                        or temp_info.st_uid != os.geteuid()):
                    die("YouTube review-token temporary file is unsafe; refusing the write")
                os.fchmod(temp_fd, 0o600)
                temp_file = os.fdopen(temp_fd, "w", encoding="utf-8")
                temp_fd = None
                with temp_file:
                    temp_file.write(payload)
                    temp_file.flush()
                    os.fsync(temp_file.fileno())
                os.replace(temp_name, path.name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
                temp_name = None
                os.fsync(dir_fd)
            finally:
                if temp_fd is not None:
                    os.close(temp_fd)
                if temp_name is not None:
                    try:
                        os.unlink(temp_name, dir_fd=dir_fd)
                    except FileNotFoundError:
                        pass
            return True
    except (OSError, ValueError, json.JSONDecodeError):
        die("YouTube review-token state could not be safely updated; refusing the write")
    finally:
        for fd in (state_fd, lock_fd, dir_fd):
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
    return False


def _yt_preview(a, *, account, action, target, current, proposed):
    # Preview rendering is only called by _yt_gate on the no-confirm path.
    # Confirmed actions must validate their token against a fresh state first.
    if getattr(a, "confirm", False):
        die("confirmed YouTube writes must pass the exact-state review gate")
    preview = _yt_preview_payload(account=account, action=action, target=target,
                                  current=current, proposed=proposed)
    jprint(preview)
    return False


def _yt_gate(a, *, account, action, target, current, proposed, execute):
    """Print an exact preview or require its short-lived-state fingerprint to apply."""
    if not getattr(a, "confirm", False):
        _yt_preview(a, account=account, action=action, target=target, current=current,
                    proposed=proposed)
        return False
    supplied = getattr(a, "review_token", None)
    if not supplied:
        die("--confirm also requires the reviewToken from the exact preview")
    issued_at = _yt_review_issue_time(supplied)
    expected = (_yt_review_token(account.get("id") if account else None, action, target,
                                 current, proposed, issued_at=issued_at)
                if issued_at is not None else None)
    if expected is None or not hmac.compare_digest(str(supplied), expected):
        fresh = _yt_preview_payload(account=account, action=action, target=target,
                                    current=current, proposed=proposed)
        note = "Preview expired or state changed; review this refreshed state before applying."
        jprint({**fresh, "mode": "stale_preview", "note": note})
        die("stale or missing review token; inspect the new preview and review again")
    effect = _yt_operation_fingerprint(account.get("id") if account else None,
                                       action, target, current, proposed)
    if not _yt_consume_review_token(supplied, effect):
        fresh = _yt_preview_payload(account=account, action=action, target=target,
                                    current=current, proposed=proposed)
        jprint({**fresh, "mode": "stale_preview",
                "note": "This preview token has already been used; review the refreshed state before applying."})
        die("review token has already been used; inspect the new preview and review again")
    execute()
    return True


def _yt_partial(action, account, target, note, *, error="readback_failed", exit_code=None, **details):
    payload = {"applied": True, "status": "partial", "verified": False, "action": action,
               "account": account, "target": target, "error": error, "note": note, **details}
    if exit_code is not None:
        payload["exitCode"] = exit_code
    jprint(payload)


def _yt_owned_playlist(svc, playlist_id, account):
    r = run(svc.playlists().list(part="id,snippet,status,contentDetails", id=playlist_id, maxResults=1))
    items = _yt_items(r, "playlist ownership lookup")
    if len(items) > 1 or r.get("nextPageToken"):
        die("playlist ownership lookup is ambiguous")
    if not items:
        die("playlist not found")
    pl = items[0]
    owner_id = (pl.get("snippet") or {}).get("channelId")
    if owner_id != account["id"]:
        die("account mismatch: playlist is not owned by the selected current channel")
    return pl


def _yt_playlist_in_mine(svc, playlist_id, account_channel_id, *, limit=1000):
    owned, owner_incomplete = _yt_mine_channels(svc, limit=1000)
    if owner_incomplete or not any(row.get("id") == account_channel_id for row in owned):
        return None
    page, count, pages = None, 0, 0
    while count < limit and pages < YT_MAX_LIST_PAGES:
        pages += 1
        page_limit = min(50, limit - count)
        r = run(svc.playlists().list(part="id,snippet", mine=True,
                                     maxResults=page_limit, pageToken=page))
        raw = _yt_items(r, "owned playlist verification")
        if len(raw) > page_limit:
            return None
        for it in raw:
            snippet = it.get("snippet") or {}
            if snippet.get("channelId") != account_channel_id:
                return None
            if it.get("id") == playlist_id:
                return True
        count += len(raw)
        page = r.get("nextPageToken")
        if not page:
            return False
    return None


def _yt_playlist_item(svc, playlist_id, item_id):
    r = run(svc.playlistItems().list(part="id,snippet,contentDetails", id=item_id, maxResults=1))
    item = next((it for it in _yt_items(r, "playlist item lookup") if it.get("id") == item_id), None)
    if not item or (item.get("snippet") or {}).get("playlistId") != playlist_id:
        die("playlist item does not match the exact playlist target")
    return item


def _yt_all_playlist_items(svc, playlist_id, *, limit=1000):
    items, page, truncated, pages = [], None, False, 0
    while len(items) < limit and pages < YT_MAX_LIST_PAGES:
        pages += 1
        remaining = limit - len(items)
        page_limit = min(50, remaining)
        r = run(svc.playlistItems().list(part="id,snippet,contentDetails", playlistId=playlist_id,
                                         maxResults=page_limit, pageToken=page))
        raw = _yt_items(r, "playlist item list")
        truncated = truncated or len(raw) > page_limit
        items.extend(raw[:page_limit])
        page = r.get("nextPageToken")
        if not page:
            return items, truncated
        if truncated:
            return items, True
    return items, bool(page) or truncated


def _yt_playlist_item_state(item):
    """Fields that identify the selected playlist target, excluding volatile API metadata."""
    snippet = item.get("snippet") or {}
    resource = snippet.get("resourceId") or {}
    details = item.get("contentDetails") or {}
    return {"id": item.get("id"), "playlistId": snippet.get("playlistId"),
            "videoId": details.get("videoId") or resource.get("videoId"),
            "position": snippet.get("position"), "title": snippet.get("title")}


def _yt_subscription_state(item):
    snippet = item.get("snippet") or {}
    resource = snippet.get("resourceId") or {}
    return {"subscriptionId": item.get("id"), "channelId": resource.get("channelId"),
            "title": snippet.get("title")}


def _yt_owned_playlists(svc, account, *, limit=1000):
    items, page, truncated, pages = [], None, False, 0
    while len(items) < limit and pages < YT_MAX_LIST_PAGES:
        pages += 1
        remaining = limit - len(items)
        page_limit = min(50, remaining)
        response = run(svc.playlists().list(part="id,snippet,status,contentDetails", mine=True,
                                            maxResults=page_limit, pageToken=page))
        raw = _yt_items(response, "owned playlist list")
        if len(raw) > page_limit:
            return [it for it in items if (it.get("snippet") or {}).get("channelId") == account["id"]], True
        truncated = truncated or len(raw) > page_limit
        items.extend(raw[:page_limit])
        page = response.get("nextPageToken")
        if not page or truncated:
            break
    return ([it for it in items if (it.get("snippet") or {}).get("channelId") == account["id"]],
            bool(page) or truncated)


def _yt_subscription_in_mine(svc, subscription_id, account_channel_id=None, *, limit=1000):
    found, page, count, pages = None, None, 0, 0
    while count < limit and pages < YT_MAX_LIST_PAGES:
        pages += 1
        remaining = limit - count
        page_limit = min(50, remaining)
        r = run(svc.subscriptions().list(part="id,snippet", mine=True,
                                         maxResults=page_limit, pageToken=page))
        items = _yt_items(r, "owned subscription lookup")
        if len(items) > page_limit:
            return None, True
        if account_channel_id is not None and any(
                (it.get("snippet") or {}).get("channelId") != account_channel_id for it in items):
            return None, True
        found = next((it for it in items if it.get("id") == subscription_id), None)
        if found:
            return found, False
        count += len(items)
        page = r.get("nextPageToken")
        if not page:
            return None, False
    return None, bool(page)


def cmd_yt_search(a):
    if (a.duration or a.caption or a.event_type) and a.type != "video":
        die("duration, caption and live-event filters apply only when --type video")
    params = {"q": a.query, "part": "snippet", "maxResults": max(1, min(a.max, 50)),
              "type": a.type}
    for key in ("channel_id", "published_after", "published_before", "duration", "caption", "event_type", "order"):
        value = getattr(a, key, None)
        if value:
            params["channelId" if key == "channel_id" else {
                "published_after": "publishedAfter", "published_before": "publishedBefore",
                "duration": "videoDuration", "caption": "videoCaption", "event_type": "eventType",
                "order": "order"}.get(key, key)] = value
    r = run(api("youtube", "v3").search().list(**params))
    raw_items = r.get("items") or []
    max_items = max(1, min(int(a.max), 50))
    page_truncated = len(raw_items) > max_items
    out = []
    for it in raw_items[:max_items]:
        sn, ident = it.get("snippet") or {}, it.get("id") or {}
        kind = a.type
        rid = ident.get("videoId" if kind == "video" else "channelId" if kind == "channel" else "playlistId")
        out.append({"id": rid, "type": kind, "title": sn.get("title"), "description": sn.get("description"),
                    "channelId": sn.get("channelId"), "channel": sn.get("channelTitle"),
                    "publishedAt": sn.get("publishedAt"),
                    "url": ("https://www.youtube.com/watch?v=" + rid if kind == "video" and rid else
                            "https://www.youtube.com/channel/" + rid if kind == "channel" and rid else
                            "https://www.youtube.com/playlist?list=" + rid if rid else None)})
    jprint({"query": a.query, "type": a.type, "count": len(out),
            "incomplete": bool(r.get("nextPageToken")) or page_truncated,
            "filters": params, "results": out})


def cmd_yt_subscriptions(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    items, page, truncated, pages = [], None, False, 0
    limit = max(1, min(int(a.max), 1000))
    while len(items) < limit and pages < YT_MAX_LIST_PAGES:
        pages += 1
        page_limit = min(50, limit - len(items))
        params = {"part": "id,snippet", "maxResults": page_limit,
                  "pageToken": page, "channelId": account["id"]}
        r = run(svc.subscriptions().list(**params))
        raw_items = r.get("items") or []
        remaining = limit - len(items)
        truncated = truncated or len(raw_items) > page_limit
        items.extend(raw_items[:page_limit])
        page = r.get("nextPageToken")
        if not page or truncated:
            break
    out = [{"subscriptionId": it.get("id"),
            "channelId": ((it.get("snippet") or {}).get("resourceId") or {}).get("channelId"),
            "title": (it.get("snippet") or {}).get("title"),
            "url": "https://www.youtube.com/channel/" + str(((it.get("snippet") or {}).get("resourceId") or {}).get("channelId") or "")}
           for it in items]
    jprint({"count": len(out), "incomplete": bool(page) or truncated,
            "account": account, "subscriptions": out})


def cmd_yt_subscribe(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc, require_single_active=True)
    existing = run(svc.subscriptions().list(part="id,snippet", mine=True, forChannelId=a.channel, maxResults=50))
    existing_items = _yt_items(existing, "subscription lookup")
    if len(existing_items) > 50 or existing.get("nextPageToken"):
        die("subscription lookup is incomplete; refusing an ambiguous subscribe")
    if any((it.get("snippet") or {}).get("channelId") != account["id"]
           or ((it.get("snippet") or {}).get("resourceId") or {}).get("channelId") != a.channel
           for it in existing_items):
        die("account mismatch: subscription list belongs to a different authenticated channel")
    found = next((it for it in existing_items
                  if ((it.get("snippet") or {}).get("resourceId") or {}).get("channelId") == a.channel), None)
    current = {"subscribed": bool(found), "subscriptionId": found.get("id") if found else None}
    proposed = {"subscribed": True, "channelId": a.channel}
    if current["subscribed"]:
        jprint({"mode": "no_change", "account": account, "target": proposed, "current": current})
        return
    def apply():
        r = run(svc.subscriptions().insert(part="snippet", body={"snippet": {
            "resourceId": {"kind": "youtube#channel", "channelId": a.channel}}}))
        try:
            r = _yt_resource(r, "subscription insert")
            verify = run(svc.subscriptions().list(part="id,snippet", mine=True,
                                                  forChannelId=a.channel, maxResults=50))
        except SystemExit as exc:
            _yt_partial("subscribe", account, proposed,
                        "The subscription request returned, but read-back failed. Check the selected account before retrying.",
                        error="subscription_readback_failed", exit_code=exc.code,
                        subscriptionId=r.get("id"), channelId=a.channel)
            return
        verify_items = _yt_items(verify, "subscription read-back")
        inserted_id = r.get("id") if isinstance(r, dict) else None
        ok = (not verify.get("nextPageToken")
              and len(verify_items) <= 50
              and inserted_id is not None
              and all((it.get("snippet") or {}).get("channelId") == account["id"] for it in verify_items)
              and any(it.get("id") == inserted_id
                      and (it.get("snippet") or {}).get("channelId") == account["id"]
                      and ((it.get("snippet") or {}).get("resourceId") or {}).get("channelId") == a.channel
                      for it in verify_items))
        jprint({"applied": True, "status": "complete" if ok else "partial", "verified": ok,
                "action": "subscribe", "account": account,
                "subscriptionId": r.get("id"), "channelId": a.channel,
                "note": None if ok else "Request returned but subscription read-back did not verify."})
    _yt_gate(a, account=account, action="subscribe", target=proposed, current=current,
             proposed=proposed, execute=apply)


def cmd_yt_unsubscribe(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc, require_single_active=True)
    item, incomplete = _yt_subscription_in_mine(svc, a.subscription_id, account["id"])
    if incomplete:
        die("subscription list is incomplete; refusing an ambiguous unsubscribe")
    if not item:
        die("subscription not found on the selected account")
    channel_id = ((item.get("snippet") or {}).get("resourceId") or {}).get("channelId")
    current = {"subscribed": True, "subscriptionId": item.get("id"), "channelId": channel_id,
               "title": (item.get("snippet") or {}).get("title")}
    proposed = {"subscribed": False, "subscriptionId": item.get("id"), "channelId": channel_id}
    def apply():
        run(svc.subscriptions().delete(id=a.subscription_id))
        try:
            verify, verify_incomplete = _yt_subscription_in_mine(svc, a.subscription_id, account["id"])
        except SystemExit as exc:
            jprint({"applied": True, "status": "partial", "verified": False,
                    "action": "unsubscribe", "account": account, "target": current,
                    "error": "subscription_readback_failed", "exitCode": exc.code,
                    "note": "The unsubscribe request ran, but read-back failed. Review the account before retrying."})
            return
        verified = verify is None and not verify_incomplete
        jprint({"applied": True, "status": "complete" if verified else "partial", "verified": verified,
                "action": "unsubscribe", "account": account, "target": current,
                "note": (None if verified else
                         "Subscription remains present after the delete request; review before retrying."
                         if verify is not None and not verify_incomplete else
                         "Subscription read-back was incomplete; confirm current state before retrying.")})
    _yt_gate(a, account=account, action="unsubscribe", target=current, current=current,
             proposed=proposed, execute=apply)


def cmd_yt_video(a):
    r = run(api("youtube", "v3").videos().list(
        part="snippet,statistics,contentDetails", id=a.video_id))
    items = r.get("items") or []
    if not items:
        die("video not found: %s" % a.video_id)
    v = items[0]
    sn = v.get("snippet") or {}
    jprint({"videoId": v.get("id"), "title": sn.get("title"), "channel": sn.get("channelTitle"),
            "channelId": sn.get("channelId"), "publishedAt": sn.get("publishedAt"),
            "duration": (v.get("contentDetails") or {}).get("duration"),
            "statistics": v.get("statistics")})
def cmd_contacts_list(a):
    r = run(
        api("people")
        .people()
        .connections()
        .list(
            resourceName="people/me",
            pageSize=a.max,
            personFields="names,emailAddresses,phoneNumbers",
        )
    )
    people = []
    for p in r.get("connections", []):
        people.append(
            {
                "resourceName": p.get("resourceName"),
                "name": (p.get("names") or [{}])[0].get("displayName"),
                "emails": [e.get("value") for e in p.get("emailAddresses", [])],
                "phones": [h.get("value") for h in p.get("phoneNumbers", [])],
            }
        )
    jprint({"count": len(people), "totalPeople": r.get("totalPeople"), "people": people})


def cmd_contacts_search(a):
    r = run(
        api("people")
        .people()
        .searchContacts(
            query=a.query,
            readMask="names,emailAddresses,phoneNumbers",
            pageSize=10,
        )
    )
    out = []
    for res in r.get("results", []):
        p = res.get("person", {})
        out.append(
            {
                "resourceName": p.get("resourceName"),
                "name": (p.get("names") or [{}])[0].get("displayName"),
                "emails": [e.get("value") for e in p.get("emailAddresses", [])],
                "phones": [h.get("value") for h in p.get("phoneNumbers", [])],
            }
        )
    jprint({"query": a.query, "count": len(out), "results": out})


def cmd_contacts_add(a):
    body = {"names": [{"givenName": a.name}]}
    if a.email:
        body["emailAddresses"] = [{"value": a.email}]
    if a.phone:
        body["phoneNumbers"] = [{"value": a.phone}]
    r = run(api("people").people().createContact(body=body))
    jprint({"created": True, "resourceName": r.get("resourceName"),
            "name": (r.get("names") or [{}])[0].get("displayName")})


def cmd_contacts_update(a):
    svc = api("people")
    cur = run(svc.people().get(resourceName=a.resource_name,
                               personFields="names,emailAddresses,phoneNumbers,metadata"))
    body = {"resourceName": a.resource_name, "etag": cur.get("etag")}
    fields = []

    def first_then_rest(key, value):
        # updatePersonFields replaces the WHOLE list: put the new value first
        # (primary) and keep every other entry the contact already has.
        rest = [{k: v for k, v in e.items() if k != "metadata"} for e in cur.get(key, [])
                if (e.get("value") or "").strip().lower() != value.strip().lower()]
        return [{"value": value}] + rest

    if a.name:
        old = dict((cur.get("names") or [{}])[0])
        keep = {k: old[k] for k in ("familyName", "middleName", "honorificPrefix", "honorificSuffix")
                if old.get(k)}
        body["names"] = [dict(keep, givenName=a.name)]
        fields.append("names")
    if a.email:
        body["emailAddresses"] = first_then_rest("emailAddresses", a.email)
        fields.append("emailAddresses")
    if a.phone:
        body["phoneNumbers"] = first_then_rest("phoneNumbers", a.phone)
        fields.append("phoneNumbers")
    if not fields:
        die("nothing to update: pass --name/--email/--phone")
    r = run(svc.people().updateContact(resourceName=a.resource_name,
                                       updatePersonFields=",".join(fields), body=body))
    jprint({"updated": True, "resourceName": r.get("resourceName"),
            "name": (r.get("names") or [{}])[0].get("displayName")})


def cmd_contacts_other(a):
    r = run(api("people").otherContacts().list(
        readMask="names,emailAddresses,phoneNumbers", pageSize=a.max))
    out = [{"resourceName": p.get("resourceName"),
            "name": (p.get("names") or [{}])[0].get("displayName"),
            "emails": [e.get("value") for e in p.get("emailAddresses", [])]}
           for p in r.get("otherContacts", [])]
    jprint({"count": len(out), "otherContacts": out})


def cmd_forms_get(a):
    svc = api("forms")
    f = run(svc.forms().get(formId=a.form_id))
    info = f.get("info") or {}
    out = {
        "title": info.get("title"),
        "description": info.get("description"),
        "formId": a.form_id,
        "responderUri": f.get("responderUri"),
        "items": [it.get("title") for it in f.get("items", [])],
    }
    if a.responses:
        r = run(svc.forms().responses().list(formId=a.form_id))
        out["responses"] = r.get("responses", [])
    jprint(out)


def cmd_forms_create(a):
    # create accepts ONLY info.title + info.documentTitle (documentTitle is
    # read-only afterwards); description and all content go through batchUpdate.
    f = run(api("forms").forms().create(
        body={"info": {"title": a.title, "documentTitle": a.title}}))
    fid = f.get("formId")
    if a.description:
        run(
            api("forms").forms().batchUpdate(
                formId=fid,
                body={"requests": [{"updateFormInfo": {
                    "info": {"description": a.description},
                    "updateMask": "description"}}]},
            )
        )
    jprint({"created": True, "formId": fid,
            "responderUri": f.get("responderUri"),
            "link": "https://docs.google.com/forms/d/%s/edit" % fid})


def cmd_forms_add_question(a):
    q = {"required": bool(a.required)}
    if a.type in ("choice", "checkbox"):
        options = [o.strip() for o in (a.options or "").split(",") if o.strip()]
        if not options:
            die("--type %s needs --options opt1,opt2" % a.type)
        q["choiceQuestion"] = {
            "type": "RADIO" if a.type == "choice" else "CHECKBOX",
            "options": [{"value": o} for o in options],
        }
    elif a.type == "paragraph":
        q["textQuestion"] = {"paragraph": True}
    else:  # plain short-answer text: the question kind must still be present
        q["textQuestion"] = {}
    cur = run(api("forms").forms().get(formId=a.form_id))
    idx = a.index if a.index is not None else len(cur.get("items") or [])
    req = {"createItem": {"item": {"title": a.title, "questionItem": {"question": q}},
                          "location": {"index": idx}}}
    r = run(api("forms").forms().batchUpdate(formId=a.form_id, body={"requests": [req]}))
    reply = ((r.get("replies") or [{}])[0].get("createItem") or {})
    jprint({"formId": a.form_id, "created": reply.get("itemId") or True,
            "title": a.title, "type": a.type})


def cmd_forms_accepting(a):
    want = a.state.lower() in ("on", "true", "yes", "1")
    svc = api("forms")
    published = True  # accepting responses needs a published form
    if not want:
        # Turning responses off must not publish an unpublished form.
        state = (run(svc.forms().get(formId=a.form_id)).get("publishSettings") or {}).get("publishState") or {}
        published = bool(state.get("isPublished", True))
    r = run(
        svc.forms().setPublishSettings(
            formId=a.form_id,
            body={"publishSettings": {"publishState": {"isPublished": published,
                                                       "isAcceptingResponses": want}},
                  "updateMask": "publishState.isPublished,publishState.isAcceptingResponses"},
        )
    )
    jprint({"formId": a.form_id, "acceptingResponses": want,
            "responderUri": r.get("responderUri")})


def cmd_yt_captions(a):
    r = run(api("youtube", "v3").captions().list(part="snippet", videoId=a.video_id))
    tracks = [{"id": i.get("id"),
               "language": (i.get("snippet") or {}).get("language"),
               "name": (i.get("snippet") or {}).get("name"),
               "kind": (i.get("snippet") or {}).get("trackKind")}
              for i in r.get("items", [])]
    jprint({"count": len(tracks), "captionTracks": tracks})


def cmd_yt_upload(a):
    path = os.path.expanduser(a.path)
    if not os.path.isfile(path):
        die("file not found: %s" % path)
    if not a.confirm:
        jprint({"mode": "preview", "note": "nothing uploaded - add --confirm",
                "file": path, "title": a.title or os.path.basename(path),
                "privacy": a.privacy, "quota": "costs 1600 units of the daily 10,000"})
        return
    try:  # after the gate, so a preview works and a missing library names the fix
        from googleapiclient.http import MediaFileUpload
    except ImportError as e:
        die("missing dependency (%s) - run google-connect.sh first" % e)
    body = {"snippet": {"title": a.title or os.path.basename(path)},
            "status": {"privacyStatus": a.privacy}}
    if a.description:
        body["snippet"]["description"] = a.description
    if a.tags:
        body["snippet"]["tags"] = [t.strip() for t in a.tags.split(",") if t.strip()]
    media = MediaFileUpload(path, resumable=True)
    r = run(api("youtube", "v3").videos().insert(part="snippet,status",
                                                 body=body, media_body=media))
    jprint({"uploaded": True, "videoId": r.get("id"),
            "title": (r.get("snippet") or {}).get("title"),
            "privacy": (r.get("status") or {}).get("privacyStatus")})


def cmd_yt_playlists(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    limit, page, out, raw_count, pages, truncated = (1000 if a.all else max(1, min(int(a.max), 1000))), None, [], 0, 0, False
    while len(out) < limit and raw_count < 1000 and pages < YT_MAX_LIST_PAGES:
        pages += 1
        page_limit = min(50, limit - len(out), 1000 - raw_count)
        params = {"part": "snippet,contentDetails,status", "mine": True,
                  "maxResults": page_limit, "pageToken": page}
        r = run(svc.playlists().list(**params))
        raw_items = r.get("items") or []
        remaining_raw = 1000 - raw_count
        truncated = truncated or len(raw_items) > page_limit
        raw_items = raw_items[:page_limit]
        raw_count += len(raw_items)
        matched = [{"playlistId": pl.get("id"), "title": (pl.get("snippet") or {}).get("title"),
                     "description": (pl.get("snippet") or {}).get("description") or "",
                     "channelId": (pl.get("snippet") or {}).get("channelId"),
                     "items": (pl.get("contentDetails") or {}).get("itemCount"),
                     "privacy": (pl.get("status") or {}).get("privacyStatus")}
                    for pl in raw_items
                    if (pl.get("snippet") or {}).get("channelId") == account["id"]]
        remaining = limit - len(out)
        truncated = truncated or len(matched) > remaining
        out.extend(matched[:remaining])
        page = r.get("nextPageToken")
        if not page or truncated:
            break
    jprint({"count": len(out), "incomplete": bool(page) or truncated,
            "account": account, "playlists": out})


def cmd_yt_playlist_items(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    _yt_owned_playlist(svc, a.playlist_id, account)
    items, incomplete = _yt_all_playlist_items(svc, a.playlist_id, limit=max(1, min(int(a.max), 1000)))
    out = []
    for it in items:
        sn = it.get("snippet") or {}
        details = it.get("contentDetails") or {}
        resource = sn.get("resourceId") or {}
        vid = details.get("videoId") or resource.get("videoId")
        out.append({"itemId": it.get("id"), "videoId": vid, "title": sn.get("title"),
                    "channelId": sn.get("videoOwnerChannelId"), "channel": sn.get("videoOwnerChannelTitle"),
                    "position": sn.get("position"), "url": "https://www.youtube.com/watch?v=" + str(vid or "")})
    jprint({"playlistId": a.playlist_id, "account": account, "count": len(out),
            "incomplete": incomplete, "items": out})


def cmd_yt_playlist_create(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc, require_single_active=True)
    proposed = {"title": a.title.strip(), "description": (a.description or "").strip(),
                "privacy": a.privacy}
    if not proposed["title"]:
        die("playlist title must not be empty")
    target = {"accountChannelId": account["id"]}
    existing, incomplete = _yt_owned_playlists(svc, account)
    if incomplete:
        die("owned playlist list is incomplete; refusing to preview a create action")
    matching = sorted(it.get("id") for it in existing
                      if (it.get("snippet") or {}).get("title") == proposed["title"] and it.get("id"))
    current = {"matchingPlaylistIds": matching}
    def apply():
        body = {"snippet": {"title": proposed["title"], "description": proposed["description"]},
                "status": {"privacyStatus": proposed["privacy"]}}
        r = run(svc.playlists().insert(part="snippet,status", body=body))
        try:
            r = _yt_resource(r, "playlist creation")
            check = run(svc.playlists().list(part="snippet,status", id=r.get("id"), maxResults=1))
            check_items = _yt_items(check, "playlist creation read-back")
        except SystemExit as exc:
            _yt_partial("playlist-create", account, target,
                        "Playlist creation returned, but read-back failed. Check the selected account before creating another.",
                        error="playlist_readback_failed", exit_code=exc.code,
                        playlistId=r.get("id"), proposed=proposed)
            return
        found = next((it for it in check_items if it.get("id") == r.get("id")), None)
        found_sn, found_status = (found.get("snippet") or {}) if found else {}, (found.get("status") or {}) if found else {}
        actual = {"title": found_sn.get("title"), "description": found_sn.get("description") or "",
                  "privacy": found_status.get("privacyStatus")}
        if not found or found_sn.get("channelId") != account["id"] or actual != proposed:
            jprint({"applied": True, "status": "partial", "verified": False,
                    "playlistId": r.get("id"), "account": account,
                    "actual": actual, "proposed": proposed,
                    "note": "Creation returned but exact owner and requested fields did not all match; review manually."})
            return
        jprint({"applied": True, "status": "complete", "verified": True, "playlistId": r.get("id"),
                "title": actual["title"], "privacy": actual["privacy"], "account": account})
    _yt_gate(a, account=account, action="playlist-create", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_playlist_add(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    pl = _yt_owned_playlist(svc, a.playlist_id, account)
    video = run(svc.videos().list(part="id,snippet", id=a.video_id))
    if not (video.get("items") or []):
        die("video not found")
    items, incomplete = _yt_all_playlist_items(svc, a.playlist_id)
    if incomplete:
        die("playlist items are incomplete; refusing to preview a duplicate-prone add")
    if any(((it.get("contentDetails") or {}).get("videoId") or
            ((it.get("snippet") or {}).get("resourceId") or {}).get("videoId")) == a.video_id for it in items):
        jprint({"mode": "no_change", "account": account, "playlistId": a.playlist_id,
                "videoId": a.video_id, "reason": "video is already in the playlist"})
        return
    target = {"playlistId": a.playlist_id, "playlistTitle": (pl.get("snippet") or {}).get("title"),
              "videoId": a.video_id, "videoTitle": (video["items"][0].get("snippet") or {}).get("title")}
    proposed = {"containsVideo": True}
    def apply():
        r = run(svc.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": a.playlist_id, "resourceId": {"kind": "youtube#video", "videoId": a.video_id}}}))
        try:
            r = _yt_resource(r, "playlist add")
            after, after_incomplete = _yt_all_playlist_items(svc, a.playlist_id)
        except SystemExit as exc:
            _yt_partial("playlist-add", account, target,
                        "The add request returned, but read-back failed. Check the destination before retrying.",
                        error="playlist_readback_failed", exit_code=exc.code,
                        itemId=r.get("id"), playlistId=a.playlist_id, videoId=a.video_id)
            return
        verified = bool(r.get("id")) and not after_incomplete and any(
            it.get("id") == r.get("id") and
            ((it.get("contentDetails") or {}).get("videoId") or
             ((it.get("snippet") or {}).get("resourceId") or {}).get("videoId")) == a.video_id
            for it in after)
        jprint({"applied": True, "status": "complete" if verified else "partial", "verified": verified,
                "itemId": r.get("id"), "playlistId": a.playlist_id,
                "videoId": a.video_id, "account": account,
                "note": None if verified else "Add returned but read-back did not verify; do not retry until reviewed."})
    _yt_gate(a, account=account, action="playlist-add", target=target,
             current={"containsVideo": False}, proposed=proposed, execute=apply)


def cmd_yt_playlist_update(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    playlist = _yt_owned_playlist(svc, a.playlist_id, account)
    sn, status = playlist.get("snippet") or {}, playlist.get("status") or {}
    current = {"title": sn.get("title"), "description": sn.get("description") or "",
               "privacy": status.get("privacyStatus")}
    proposed = {"title": a.title if a.title is not None else current["title"],
                "description": a.description if a.description is not None else current["description"],
                "privacy": a.privacy if a.privacy is not None else current["privacy"]}
    if not isinstance(proposed["title"], str) or not proposed["title"].strip():
        die("playlist title must not be empty")
    target = {"playlistId": a.playlist_id, "title": current["title"]}
    if current == proposed:
        jprint({"mode": "no_change", "account": account, "target": target, "current": current})
        return
    def apply():
        body = {"id": a.playlist_id}
        parts = []
        if proposed["title"] != current["title"] or proposed["description"] != current["description"]:
            snippet = {"title": proposed["title"], "description": proposed["description"]}
            if sn.get("defaultLanguage"):
                snippet["defaultLanguage"] = sn["defaultLanguage"]
            body["snippet"] = snippet
            parts.append("snippet")
        if proposed["privacy"] != current["privacy"]:
            body["status"] = {"privacyStatus": proposed["privacy"]}
            parts.append("status")
        run(svc.playlists().update(part=",".join(parts), body=body))
        try:
            after = _yt_owned_playlist(svc, a.playlist_id, account)
        except SystemExit as exc:
            _yt_partial("playlist-update", account, target,
                        "The playlist update ran, but read-back failed. Check the playlist before retrying.",
                        error="playlist_readback_failed", exit_code=exc.code,
                        current=current, proposed=proposed)
            return
        after_sn, after_status = after.get("snippet") or {}, after.get("status") or {}
        actual = {"title": after_sn.get("title"), "description": after_sn.get("description") or "",
                  "privacy": after_status.get("privacyStatus")}
        verified = actual == proposed
        jprint({"applied": True, "status": "complete" if verified else "partial",
                "verified": verified, "account": account,
                "target": target, "current": current, "proposed": proposed, "actual": actual})
    _yt_gate(a, account=account, action="playlist-update", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_playlist_delete(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    playlist = _yt_owned_playlist(svc, a.playlist_id, account)
    sn, details = playlist.get("snippet") or {}, playlist.get("contentDetails") or {}
    items, incomplete = _yt_all_playlist_items(svc, a.playlist_id)
    if incomplete:
        die("playlist membership snapshot is incomplete; refusing a destructive preview")
    reported_count = details.get("itemCount")
    if type(reported_count) is not int or reported_count != len(items):
        die("playlist membership snapshot does not match YouTube's reported item count; refusing deletion")
    snapshot = [_yt_playlist_item_state(it) for it in items]
    snapshot.sort(key=lambda row: (row.get("position") is None, row.get("position"), row.get("id") or ""))
    current = {"title": sn.get("title"), "itemCount": details.get("itemCount"),
               "privacy": (playlist.get("status") or {}).get("privacyStatus"),
               "itemsSnapshot": hashlib.sha256(_yt_canonical_json(snapshot).encode("utf-8")).hexdigest(),
               "items": snapshot}
    target, proposed = {"playlistId": a.playlist_id, "title": current["title"]}, {"deleted": True}
    def apply():
        run(svc.playlists().delete(id=a.playlist_id))
        try:
            still_present = _yt_playlist_in_mine(svc, a.playlist_id, account["id"])
        except SystemExit as exc:
            _yt_partial("playlist-delete", account, target,
                        "The delete request ran, but read-back failed. Check the selected account before retrying.",
                        error="playlist_readback_failed", exit_code=exc.code)
            return
        verified = still_present is False
        note = ("Playlist deletion cannot be undone through this tool." if verified else
                "Playlist deletion ran, but read-back was incomplete; confirm its current state before retrying."
                if still_present is None else
                "Playlist deletion ran, but the playlist is still present; review its current state.")
        jprint({"applied": True, "status": "complete" if verified else "partial", "verified": verified,
                "account": account, "target": target, "note": note})
    _yt_gate(a, account=account, action="playlist-delete", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_playlist_remove(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    pl = _yt_owned_playlist(svc, a.playlist_id, account)
    item = _yt_playlist_item(svc, a.playlist_id, a.item_id)
    sn, details = item.get("snippet") or {}, item.get("contentDetails") or {}
    current = {"itemId": item.get("id"), "videoId": details.get("videoId") or (sn.get("resourceId") or {}).get("videoId"),
               "title": sn.get("title"), "position": sn.get("position")}
    target, proposed = {"playlistId": a.playlist_id, "playlistTitle": (pl.get("snippet") or {}).get("title"),
                        "itemId": a.item_id}, {"inPlaylist": False}
    def apply():
        run(svc.playlistItems().delete(id=a.item_id))
        try:
            after, incomplete = _yt_all_playlist_items(svc, a.playlist_id)
        except SystemExit as exc:
            _yt_partial("playlist-remove", account, target,
                        "Removal ran, but playlist read-back failed. Check the item before retrying.",
                        error="playlist_readback_failed", exit_code=exc.code, current=current)
            return
        exists = any(it.get("id") == a.item_id for it in after)
        verified = not exists and not incomplete
        jprint({"applied": True, "status": "complete" if verified else "partial",
                "verified": verified, "account": account, "target": target, "current": current,
                "note": ("Re-add the video to undo this removal." if verified else
                         "The playlist item remains after the delete request; review before retrying."
                         if exists else
                         "Read-back was incomplete; confirm whether the item remains before retrying.")})
    _yt_gate(a, account=account, action="playlist-remove", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_playlist_reorder(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    playlist = _yt_owned_playlist(svc, a.playlist_id, account)
    item = _yt_playlist_item(svc, a.playlist_id, a.item_id)
    sn = item.get("snippet") or {}
    current = {"itemId": a.item_id, "videoId": (sn.get("resourceId") or {}).get("videoId"),
               "position": sn.get("position")}
    if a.position < 0:
        die("position must not be negative")
    proposed = {"position": a.position}
    total = (playlist.get("contentDetails") or {}).get("itemCount")
    if isinstance(total, int) and proposed["position"] >= total:
        die("position must be within the current playlist item count")
    target = {"playlistId": a.playlist_id, "itemId": a.item_id, "title": sn.get("title")}
    if current["position"] == proposed["position"]:
        jprint({"mode": "no_change", "account": account, "target": target,
                "current": current, "proposed": proposed})
        return
    def apply():
        body = {"id": a.item_id, "snippet": {"playlistId": a.playlist_id,
                "resourceId": (item.get("snippet") or {}).get("resourceId"), "position": proposed["position"]}}
        run(svc.playlistItems().update(part="snippet", body=body))
        try:
            after = _yt_playlist_item(svc, a.playlist_id, a.item_id)
        except SystemExit as exc:
            _yt_partial("playlist-reorder", account, target,
                        "The reorder request ran, but read-back failed. Check the playlist order before retrying.",
                        error="playlist_readback_failed", exit_code=exc.code,
                        current=current, proposed=proposed)
            return
        actual = (after.get("snippet") or {}).get("position")
        verified = actual == proposed["position"]
        jprint({"applied": True, "status": "complete" if verified else "partial",
                "verified": verified, "account": account,
                "target": target, "current": current, "proposed": proposed, "actualPosition": actual,
                "note": None if actual == proposed["position"] else "Read-back differs; review before retrying."})
    _yt_gate(a, account=account, action="playlist-reorder", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_playlist_move(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc)
    if a.source_playlist_id == a.destination_playlist_id:
        die("source and destination playlists must be different")
    src = _yt_owned_playlist(svc, a.source_playlist_id, account)
    dst = _yt_owned_playlist(svc, a.destination_playlist_id, account)
    item = _yt_playlist_item(svc, a.source_playlist_id, a.item_id)
    sn = item.get("snippet") or {}
    video_id = (item.get("contentDetails") or {}).get("videoId") or (sn.get("resourceId") or {}).get("videoId")
    if not video_id:
        die("source playlist item does not identify a video")
    dst_items, dst_incomplete = _yt_all_playlist_items(svc, a.destination_playlist_id)
    if dst_incomplete:
        die("destination playlist is incomplete; refusing to preview a duplicate-prone move or copy")
    if any(((it.get("contentDetails") or {}).get("videoId") or
            ((it.get("snippet") or {}).get("resourceId") or {}).get("videoId")) == video_id for it in dst_items):
        die("destination already contains this video; move preview would create a duplicate")
    target = {"sourcePlaylistId": a.source_playlist_id,
              "sourcePlaylistTitle": (src.get("snippet") or {}).get("title"),
              "destinationPlaylistId": a.destination_playlist_id,
              "destinationPlaylistTitle": (dst.get("snippet") or {}).get("title"),
              "itemId": a.item_id, "videoId": video_id, "videoTitle": sn.get("title")}
    copy_only = bool(getattr(a, "copy_only", False))
    current, proposed = {"sourceContainsItem": True, "destinationContainsVideo": False}, {
        "sourceContainsItem": True if copy_only else False, "destinationContainsVideo": True}
    def apply():
        added = run(svc.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": a.destination_playlist_id,
            "resourceId": {"kind": "youtube#video", "videoId": video_id}}}))
        if not isinstance(added, dict):
            jprint({"applied": True, "status": "partial", "verified": False,
                    "destinationCopyId": None, "sourceItemRetained": True,
                    "account": account, "target": target, "error": "invalid_insert_response",
                    "note": "The destination insert may have succeeded, but its response was malformed. The source was retained; inspect both playlists before retrying."})
            return
        copy_id = added.get("id")
        try:
            check, incomplete = _yt_all_playlist_items(svc, a.destination_playlist_id)
        except SystemExit as exc:
            jprint({"applied": True, "status": "partial", "verified": False,
                    "destinationCopyId": copy_id, "sourceItemRetained": True,
                    "account": account, "target": target, "error": "destination_readback_failed",
                    "exitCode": exc.code,
                    "note": "The destination insert may have succeeded, but read-back failed. The source was retained; inspect both playlists before retrying."})
            return
        copy = next((it for it in check if copy_id and it.get("id") == copy_id
                     and ((it.get("contentDetails") or {}).get("videoId") or
                          ((it.get("snippet") or {}).get("resourceId") or {}).get("videoId")) == video_id
                     and (it.get("snippet") or {}).get("playlistId") == a.destination_playlist_id), None)
        if not copy or incomplete:
            jprint({"applied": True, "status": "partial", "verified": False, "destinationCopyId": copy_id,
                    "sourceItemRetained": True, "account": account, "target": target,
                    "note": "The exact destination copy could not be verified. The source was retained; review manually."})
            return
        if copy_only:
            jprint({"applied": True, "status": "copied", "verified": True,
                    "destinationCopyId": copy.get("id"), "sourceItemRetained": True,
                    "account": account, "target": target})
            return
        # Only remove the source after the destination copy has an exact read-back.
        try:
            run(svc.playlistItems().delete(id=a.item_id))
        except SystemExit as exc:  # gapi.run reports a sanitized API failure and exits
            jprint({"applied": True, "status": "partial", "verified": False,
                    "destinationCopyId": copy.get("id"), "sourceItemRetained": None,
                    "account": account, "target": target, "error": "delete_outcome_unknown", "exitCode": exc.code,
                    "note": "Destination copy verified, but the source removal outcome is unknown. Check both playlists before retrying."})
            return
        try:
            remaining, source_incomplete = _yt_all_playlist_items(svc, a.source_playlist_id)
        except SystemExit as exc:
            jprint({"applied": True, "status": "partial", "verified": False,
                    "destinationCopyId": copy.get("id"), "sourceItemRetained": None,
                    "account": account, "target": target, "error": "source_readback_failed",
                    "exitCode": exc.code,
                    "note": "The destination copy is verified, but source read-back failed after the removal request. Check both playlists before retrying."})
            return
        found_source = any(it.get("id") == a.item_id for it in remaining)
        source_retained = True if found_source else None if source_incomplete else False
        verified = source_retained is False
        jprint({"applied": True, "status": "complete" if verified else "partial",
                "verified": verified, "destinationCopyId": copy.get("id"),
                "sourceItemRetained": source_retained, "account": account, "target": target,
                "note": None if verified else "Source removal could not be verified. Review both playlists before retrying."})
    _yt_gate(a, account=account, action="playlist-copy" if copy_only else "playlist-move", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_rate(a):
    svc = api("youtube", "v3")
    account = _yt_owner_channel(a, svc, require_single_active=True)
    ratings = _yt_items(run(svc.videos().getRating(id=a.video_id)), "rating lookup")
    current_row = next((row for row in ratings if row.get("videoId") == a.video_id), None)
    current_rating = current_row.get("rating") if current_row else "none"
    current = {"rating": current_rating}
    proposed = {"rating": a.rating}
    target = {"videoId": a.video_id}
    if current == proposed:
        jprint({"mode": "no_change", "account": account, "target": target, "current": current})
        return
    def apply():
        run(svc.videos().rate(id=a.video_id, rating=a.rating))
        try:
            after = _yt_items(run(svc.videos().getRating(id=a.video_id)), "rating read-back")
        except SystemExit as exc:
            _yt_partial("video-rate", account, target,
                        "The rating request ran, but read-back failed. Check the current rating before retrying.",
                        error="rating_readback_failed", exit_code=exc.code,
                        current=current, proposed=proposed)
            return
        actual_row = next((row for row in after if row.get("videoId") == a.video_id), None)
        actual = actual_row.get("rating") if actual_row else None
        verified = actual_row is not None and actual == a.rating
        jprint({"applied": True, "status": "complete" if verified else "partial",
                "verified": verified, "account": account,
                "target": target, "current": current, "proposed": proposed, "actual": actual})
    _yt_gate(a, account=account, action="video-rate", target=target,
             current=current, proposed=proposed, execute=apply)


def cmd_yt_channel(a):
    svc = api("youtube", "v3")
    if a.id:
        r = run(svc.channels().list(part="snippet,statistics", id=a.id, maxResults=50))
        raw = r.get("items") or []
        items, incomplete = raw[:50], len(raw) > 50 or bool(r.get("nextPageToken"))
    else:
        items, page, pages, incomplete = [], None, 0, False
        while len(items) < 1000 and pages < YT_MAX_LIST_PAGES:
            pages += 1
            page_limit = min(50, 1000 - len(items))
            r = run(svc.channels().list(part="snippet,statistics", mine=True,
                                        maxResults=page_limit, pageToken=page))
            raw = r.get("items") or []
            remaining = 1000 - len(items)
            incomplete = incomplete or len(raw) > page_limit
            items.extend(raw[:page_limit])
            page = r.get("nextPageToken")
            if not page or incomplete:
                break
        incomplete = incomplete or bool(page)
    if not items:
        jprint({"channel": None, "channels": [], "incomplete": incomplete,
                "note": "no channel for this account"})
        return
    channels = [{
        "title": ((c.get("snippet") or {}).get("title") or "Untitled channel"),
        "id": c.get("id"),
        "statistics": c.get("statistics"),
        "custom_url": (c.get("snippet") or {}).get("customUrl"),
        "url": "https://www.youtube.com/" + str((c.get("snippet") or {}).get("customUrl") or ("channel/" + c.get("id", ""))).lstrip("/"),
    } for c in items if isinstance(c, dict) and c.get("id")]
    # Preserve the legacy one-channel fields while returning every owned
    # channel so a multi-channel account can be selected explicitly in Radar.
    result = {"channels": channels, "incomplete": incomplete}
    if len(channels) == 1:
        result.update(channels[0])
    jprint(result)


def cmd_yt_analytics(a):
    end = (datetime.now(timezone.utc) - timedelta(days=2)).date()
    start = end - timedelta(days=max(a.days, 1) - 1)  # startDate and endDate are both inclusive
    params = dict(ids="channel==MINE", startDate=start.isoformat(),
                  endDate=end.isoformat(), metrics=a.metrics)
    if a.dimensions:
        params["dimensions"] = a.dimensions
    if a.sort:
        params["sort"] = a.sort
    if a.max_results:
        params["maxResults"] = a.max_results
    if a.filters:
        params["filters"] = a.filters
    r = run(api("youtubeAnalytics", "v2").reports().query(**params))
    jprint(r)


# ---------------------------------------------------------------------------
# raw escape hatch
# ---------------------------------------------------------------------------
_MUTATING_PREFIXES = (
    "delete", "remove", "trash", "empty", "clear", "purge", "update", "patch",
    "insert", "create", "send", "modify", "move", "copy", "import", "batch",
    "watch", "untrash", "ack",
)


def _http_method(obj, name):
    """Best-effort HTTP verb for a discovery method (desc first, name heuristic)."""
    try:
        desc = getattr(obj, "_resourceDesc", None) or {}
        md = (desc.get("methods") or {}).get(name) or {}
        verb = str(md.get("httpMethod", "")).upper()
        if verb:
            return verb
    except Exception:
        pass
    if name.lower().startswith(_MUTATING_PREFIXES):
        return "POST"
    return "GET"


def cmd_postmaster_domains(a):
    # v1/v1beta1 are retired by Google (HTTP 429 "no longer supported");
    # v2 is the current Postmaster Tools API.
    r = run(api("gmailpostmastertools", "v2").domains().list(pageSize=50))
    doms = [d.get("name") for d in r.get("domains", [])]
    jprint({"count": len(doms), "domains": doms,
            "note": "empty = no domain registered in Postmaster Tools"})


def cmd_raw(a):
    if a.service in {"youtube", "youtubeAnalytics"}:
        die("YouTube API access is disabled here; use Ego Lite through Laya")
    svc = api(a.service, a.version)
    params = _json_arg(a.params or "{}", "--params")
    body = _json_arg(a.body, "--body") if a.body else None
    parts = a.method.split(".")
    # Accept both the full discovery id ("gmail.users.messages.list",
    # "forms.forms.create") and the service-relative path ("users.messages.list").
    # Both interpretations are tried, because a service whose first resource
    # shares its name (forms.forms.*) is ambiguous to strip mechanically.
    attempts = [parts]
    stripped = list(parts)
    if stripped and stripped[0] == a.service:
        stripped = stripped[1:]
    if stripped and stripped[0] == a.version:
        stripped = stripped[1:]
    if stripped and stripped != parts:
        attempts.append(stripped)
    obj, method_name = None, None
    for cand in attempts:
        probe = svc
        try:
            for part in cand[:-1]:
                probe = getattr(probe, part)()
            method_name = cand[-1]
            obj = probe
            break
        except AttributeError:
            continue
    if obj is None:
        die("unknown raw method: %s" % a.method)
    fn = getattr(obj, method_name)
    verb = _http_method(obj, method_name)
    if verb != "GET" and not a.confirm:
        jprint(
            {
                "mode": "preview",
                "note": "mutating method (%s) - nothing sent; add --confirm to execute" % verb,
                "method": a.method,
                "params": params,
                "body": body,
            }
        )
        return
    if body is not None:
        params["body"] = body
    jprint(run(fn(**params)))


# ---------------------------------------------------------------------------
# parser
# ---------------------------------------------------------------------------
def build_parser():
    p = argparse.ArgumentParser(
        prog="gapi",
        description="Google Workspace/API CLI backed by macOS Keychain "
        "(secrets are never printed).",
    )
    p.add_argument("--json", action="store_true", help="machine-readable output for status")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="verify Keychain auth and probe services")

    r = sub.add_parser("raw", help="call any discovery method directly")
    r.add_argument("service")
    r.add_argument("version")
    r.add_argument("method", help="e.g. gmail.users.messages.list or users.messages.list")
    r.add_argument("--params", default="{}")
    r.add_argument("--body", default=None)
    r.add_argument(
        "--confirm",
        action="store_true",
        help="execute mutating (non-GET) methods; otherwise a preview is printed",
    )

    g = sub.add_parser("gmail", help="Gmail")
    gs = g.add_subparsers(dest="sub", required=True)
    x = gs.add_parser("list")
    x.add_argument("--query", "-q", default=None)
    x.add_argument("--max", type=int, default=10)
    x = gs.add_parser("get")
    x.add_argument("message_id")
    gs.add_parser("labels")
    x = gs.add_parser("send")
    x.add_argument("--to", required=True)
    x.add_argument("--subject", required=True)
    x.add_argument("--body", required=True)
    x.add_argument("--cc", default=None)
    x.add_argument("--confirm", action="store_true")
    x = gs.add_parser("draft")
    x.add_argument("--to", required=True)
    x.add_argument("--subject", required=True)
    x.add_argument("--body", required=True)
    x.add_argument("--cc", default=None)
    x = gs.add_parser("attach")
    x.add_argument("message_id")
    x.add_argument("attachment_id")
    x.add_argument("--out", default=None)
    x = gs.add_parser("modify")
    x.add_argument("message_id")
    x.add_argument("--add", default=None, help="comma list of labels/ids to add")
    x.add_argument("--remove", default=None, help="comma list of labels/ids to remove")
    for _verb, _help in (("trash", "move messages to Trash (recoverable)"),
                         ("untrash", "move messages out of Trash"),
                         ("archive", "remove INBOX from messages (archive)")):
        x = gs.add_parser(_verb, help=_help)
        x.add_argument("message_ids", nargs="+", help="one or more message ids")
        x.add_argument("--confirm", action="store_true",
                       help="execute; otherwise print the plan")
    x = gs.add_parser("batch", help="batchModify: add/remove labels on many messages")
    x.add_argument("ids", nargs="+", help="one or more message ids (commas allowed)")
    x.add_argument("--add", default=None, help="comma list of labels/ids to add")
    x.add_argument("--remove", default=None, help="comma list of labels/ids to remove (INBOX archives)")
    x.add_argument("--confirm", action="store_true", help="execute; otherwise print the plan")
    x = gs.add_parser("delete", help="refused: permanent deletion is not supported")
    x.add_argument("message_ids", nargs="*")
    x = gs.add_parser("label-create")
    x.add_argument("name")
    x = gs.add_parser("drafts")
    x.add_argument("--max", type=int, default=10)
    x = gs.add_parser("draft-send")
    x.add_argument("draft_id")
    x.add_argument("--confirm", action="store_true")
    gs.add_parser("filters")
    x = gs.add_parser("vacation")
    onoff = x.add_mutually_exclusive_group()
    onoff.add_argument("--on", action="store_true")
    onoff.add_argument("--off", action="store_true")
    x.add_argument("--subject", default=None)
    x.add_argument("--message", default=None)
    x.add_argument("--confirm", action="store_true")

    d = sub.add_parser("drive", help="Google Drive")
    ds = d.add_subparsers(dest="sub", required=True)
    ds.add_parser("about")
    x = ds.add_parser("ls")
    x.add_argument("--query", "-q", default=None)
    x.add_argument("--max", type=int, default=20)
    x.add_argument("--page", default=None)
    x = ds.add_parser("download")
    x.add_argument("file_id")
    x.add_argument("--out", default=None)
    x.add_argument("--mime", default=None)
    x.add_argument("--format", default=None,
                   help="export a Google-native file as pdf|docx|xlsx|pptx|csv|tsv|txt|md|html")
    x = ds.add_parser("upload")
    x.add_argument("path")
    x.add_argument("--parent", default=None)
    x.add_argument("--name", default=None)
    x.add_argument("--mime", default=None)
    x = ds.add_parser("mkdir")
    x.add_argument("name")
    x.add_argument("--parent", default=None)
    x = ds.add_parser("trash")
    x.add_argument("file_id")
    x.add_argument("--confirm", action="store_true")
    x = ds.add_parser("untrash", help="restore a trashed file (trashed: false)")
    x.add_argument("file_id")
    x.add_argument("--confirm", action="store_true")
    x = ds.add_parser("revisions", help="list a file's revisions")
    x.add_argument("file_id")
    x = ds.add_parser("comments", help="list a file's comments")
    x.add_argument("file_id")
    x = ds.add_parser("update", help="replace a file's content in place (same id and permissions)")
    x.add_argument("file_id")
    x.add_argument("path")
    x.add_argument("--mime", default=None)
    x.add_argument("--confirm", action="store_true")
    x = ds.add_parser("info")
    x.add_argument("file_id")
    x = ds.add_parser("move")
    x.add_argument("file_id")
    x.add_argument("--to", dest="to_folder", required=True, help="destination folder id")
    x = ds.add_parser("cp")
    x.add_argument("file_id")
    x.add_argument("--name", default=None)
    x.add_argument("--parent", default=None)
    x = ds.add_parser("rename")
    x.add_argument("file_id")
    x.add_argument("name")
    x = ds.add_parser("share")
    x.add_argument("file_id")
    x.add_argument("--user", default=None, help="email address to share with")
    x.add_argument("--anyone", action="store_true", help="share as anyone-with-link (no email)")
    x.add_argument("--role", default="reader", choices=["reader", "commenter", "writer"])
    x.add_argument("--quiet", action="store_true", help="do not email the recipient")
    x.add_argument("--confirm", action="store_true",
                   help="required to share: --user (grants access, emails unless --quiet) or --anyone (public link)")
    x = ds.add_parser("perms")
    x.add_argument("file_id")
    x = ds.add_parser("unshare")
    x.add_argument("file_id")
    x.add_argument("permission_id")
    x.add_argument("--confirm", action="store_true")

    c = sub.add_parser("cal", help="Google Calendar")
    cs = c.add_subparsers(dest="sub", required=True)
    cs.add_parser("calendars")
    x = cs.add_parser("events")
    x.add_argument("--calendar", default="primary")
    x.add_argument("--days", type=int, default=7)
    x.add_argument("--max", type=int, default=25)
    x = cs.add_parser("create")
    x.add_argument("--summary", required=True)
    x.add_argument("--start", required=True)
    x.add_argument("--end", required=True)
    x.add_argument("--calendar", default="primary")
    x.add_argument("--attendees", default=None)
    x.add_argument("--description", default=None)
    x.add_argument("--location", default=None)
    x.add_argument("--notify", default=None, choices=["none", "all", "externalOnly"],
                   help="invite mails for attendees (default: all when --attendees given)")
    x.add_argument("--confirm", action="store_true", help="required when --attendees is given")
    x = cs.add_parser("delete")
    x.add_argument("event_id")
    x.add_argument("--calendar", default="primary")
    x.add_argument("--confirm", action="store_true")
    x = cs.add_parser("get")
    x.add_argument("event_id")
    x.add_argument("--calendar", default="primary")
    x = cs.add_parser("update")
    x.add_argument("event_id")
    x.add_argument("--calendar", default="primary")
    x.add_argument("--summary", default=None)
    x.add_argument("--start", default=None)
    x.add_argument("--end", default=None)
    x.add_argument("--location", default=None)
    x.add_argument("--description", default=None)
    x.add_argument("--attendees", default=None)
    x.add_argument("--notify", default="all", choices=["none", "all", "externalOnly"],
                   help="update mails to the attendees (default: all)")
    x.add_argument("--confirm", action="store_true",
                   help="required unless --notify none and no --attendees")
    x = cs.add_parser("quick")
    x.add_argument("text")
    x.add_argument("--calendar", default="primary")
    x.add_argument("--notify", default="none", choices=["none", "all", "externalOnly"])
    x = cs.add_parser("create-calendar")
    x.add_argument("title")
    x.add_argument("--description", default=None)
    x = cs.add_parser("acl")
    x.add_argument("calendar_id", nargs="?", default="primary")

    t = sub.add_parser("tasks", help="Google Tasks")
    ts = t.add_subparsers(dest="sub", required=True)
    ts.add_parser("lists")
    x = ts.add_parser("list")
    x.add_argument("--list", dest="list_id", default="@default")
    x.add_argument("--max", type=int, default=50)
    x.add_argument("--all", action="store_true")
    x = ts.add_parser("add")
    x.add_argument("title")
    x.add_argument("--list", dest="list_id", default="@default")
    x.add_argument("--notes", default=None)
    x.add_argument("--due", default=None)
    x = ts.add_parser("done")
    x.add_argument("task_id")
    x.add_argument("--list", dest="list_id", default="@default")
    x = ts.add_parser("edit")
    x.add_argument("task_id")
    x.add_argument("--list", dest="list_id", default="@default")
    x.add_argument("--title", default=None)
    x.add_argument("--notes", default=None)
    x.add_argument("--due", default=None)
    x.add_argument("--status", default=None, choices=["needsAction", "completed"])

    doc = sub.add_parser("docs", help="Google Docs")
    docp = doc.add_subparsers(dest="sub", required=True)
    x = docp.add_parser("get")
    x.add_argument("doc_id")
    x = docp.add_parser("create")
    x.add_argument("title")
    x.add_argument("--text", default=None)
    x = docp.add_parser("append")
    x.add_argument("doc_id")
    x.add_argument("text")

    sh = sub.add_parser("sheets", help="Google Sheets")
    shp = sh.add_subparsers(dest="sub", required=True)
    x = shp.add_parser("get")
    x.add_argument("sheet_id")
    x.add_argument("range", nargs="?", default=None)
    x = shp.add_parser("update")
    x.add_argument("sheet_id")
    x.add_argument("range")
    x.add_argument("values_json")
    x.add_argument("--confirm", action="store_true")
    x = shp.add_parser("append")
    x.add_argument("sheet_id")
    x.add_argument("range")
    x.add_argument("values_json")
    x = shp.add_parser("create")
    x.add_argument("title")
    x = shp.add_parser("tabs")
    x.add_argument("sheet_id")
    x = shp.add_parser("add-tab")
    x.add_argument("sheet_id")
    x.add_argument("title")
    x = shp.add_parser("rename-tab")
    x.add_argument("sheet_id")
    x.add_argument("old_title")
    x.add_argument("new_title")

    sl = sub.add_parser("slides", help="Google Slides")
    slp = sl.add_subparsers(dest="sub", required=True)
    x = slp.add_parser("get")
    x.add_argument("pres_id")
    x = slp.add_parser("create")
    x.add_argument("title")
    x = slp.add_parser("add-slide")
    x.add_argument("pres_id")
    x.add_argument("--title", default=None)
    x.add_argument("--layout", default="TITLE_AND_BODY")
    x.add_argument("--index", type=int, default=None)
    x = slp.add_parser("replace")
    x.add_argument("pres_id")
    x.add_argument("find")
    x.add_argument("replace")
    x.add_argument("--match-case", action="store_true")
    x = slp.add_parser("thumb")
    x.add_argument("pres_id")
    x.add_argument("slide_id")
    x.add_argument("--size", default="LARGE", choices=["SMALL", "MEDIUM", "LARGE"])

    ct = sub.add_parser("contacts", help="Google Contacts")
    ctp = ct.add_subparsers(dest="sub", required=True)
    x = ctp.add_parser("list")
    x.add_argument("--max", type=int, default=25)
    x = ctp.add_parser("search")
    x.add_argument("query")
    x = ctp.add_parser("add")
    x.add_argument("--name", required=True)
    x.add_argument("--email", default=None)
    x.add_argument("--phone", default=None)
    x = ctp.add_parser("update")
    x.add_argument("resource_name", help="people/c123... (from contacts list/search)")
    x.add_argument("--name", default=None)
    x.add_argument("--email", default=None)
    x.add_argument("--phone", default=None)
    x = ctp.add_parser("other")
    x.add_argument("--max", type=int, default=50)

    pm = sub.add_parser("postmaster", help="Gmail Postmaster Tools")
    pmp = pm.add_subparsers(dest="sub", required=True)
    pmp.add_parser("domains")

    f = sub.add_parser("forms", help="Google Forms")
    fp = f.add_subparsers(dest="sub", required=True)
    x = fp.add_parser("get")
    x.add_argument("form_id")
    x.add_argument("--responses", action="store_true")
    x = fp.add_parser("create")
    x.add_argument("title")
    x.add_argument("--description", default="")
    x = fp.add_parser("add-question")
    x.add_argument("form_id")
    x.add_argument("title")
    x.add_argument("--type", default="text",
                   choices=["text", "paragraph", "choice", "checkbox"])
    x.add_argument("--options", default="", help="comma list, for --type choice/checkbox")
    x.add_argument("--required", action="store_true")
    x.add_argument("--index", type=int, default=None)
    x = fp.add_parser("accepting")
    x.add_argument("form_id")
    x.add_argument("state", choices=["on", "off"], help="accept new responses on/off")

    y = sub.add_parser("yt", help="YouTube")
    yp = y.add_subparsers(dest="sub", required=True)

    def review_args(parser, *, owned=False):
        parser.add_argument("--confirm", action="store_true", help="apply only after reviewing the exact preview")
        parser.add_argument("--review-token", default=None, help="token printed by the current exact preview")
        if owned:
            parser.add_argument("--channel-id", default=None,
                                help="the exact currently owned channel (required when the account has multiple channels)")

    x = yp.add_parser("search")
    x.add_argument("query")
    x.add_argument("--max", type=int, default=10)
    x.add_argument("--type", choices=["video", "channel", "playlist"], default="video")
    x.add_argument("--channel-id", default=None)
    x.add_argument("--published-after", default=None)
    x.add_argument("--published-before", default=None)
    x.add_argument("--duration", choices=["short", "medium", "long"], default=None)
    x.add_argument("--caption", choices=["any", "closedCaption", "none"], default=None)
    x.add_argument("--event-type", choices=["completed", "live", "upcoming"], default=None)
    x.add_argument("--order", choices=["relevance", "date", "rating", "viewCount", "title", "videoCount"], default=None)
    x = yp.add_parser("channel")
    x.add_argument("--id", default=None)
    x = yp.add_parser("analytics")
    x.add_argument("--days", type=int, default=28)
    x.add_argument("--metrics", default="views,estimatedMinutesWatched,subscribersGained")
    x.add_argument("--dimensions", default=None, help="e.g. video,day or insightTrafficSourceType")
    x.add_argument("--sort", default=None, help="e.g. -views")
    x.add_argument("--max-results", dest="max_results", type=int, default=None)
    x.add_argument("--filters", default=None, help="e.g. video==VIDEO_ID or country==ES")
    x = yp.add_parser("video")
    x.add_argument("video_id")
    x = yp.add_parser("captions")
    x.add_argument("video_id")
    x = yp.add_parser("subscriptions")
    x.add_argument("--max", type=int, default=250)
    x.add_argument("--channel-id")
    x = yp.add_parser("subscribe")
    x.add_argument("channel")
    review_args(x, owned=True)
    x = yp.add_parser("unsubscribe")
    x.add_argument("subscription_id")
    review_args(x, owned=True)
    x = yp.add_parser("upload")
    x.add_argument("path")
    x.add_argument("--title", default=None)
    x.add_argument("--description", default=None)
    x.add_argument("--privacy", default="private",
                   choices=["private", "unlisted", "public"])
    x.add_argument("--tags", default=None)
    x.add_argument("--confirm", action="store_true")
    x = yp.add_parser("playlists")
    x.add_argument("--max", type=int, default=25)
    x.add_argument("--all", action="store_true", help="list up to 1000 owned playlists")
    x.add_argument("--channel-id", default=None)
    x = yp.add_parser("playlist-items")
    x.add_argument("playlist_id")
    x.add_argument("--max", type=int, default=1000)
    x.add_argument("--channel-id", default=None)
    x = yp.add_parser("playlist-create")
    x.add_argument("title")
    x.add_argument("--description", default=None)
    x.add_argument("--privacy", default="private", choices=["private", "public", "unlisted"])
    review_args(x, owned=True)
    x = yp.add_parser("playlist-add")
    x.add_argument("playlist_id")
    x.add_argument("video_id")
    review_args(x, owned=True)
    x = yp.add_parser("playlist-update")
    x.add_argument("playlist_id")
    x.add_argument("--title", default=None)
    x.add_argument("--description", default=None)
    x.add_argument("--privacy", choices=["private", "public", "unlisted"], default=None)
    review_args(x, owned=True)
    x = yp.add_parser("playlist-delete")
    x.add_argument("playlist_id")
    review_args(x, owned=True)
    x = yp.add_parser("playlist-remove")
    x.add_argument("playlist_id")
    x.add_argument("item_id")
    review_args(x, owned=True)
    x = yp.add_parser("playlist-reorder")
    x.add_argument("playlist_id")
    x.add_argument("item_id")
    x.add_argument("position", type=int)
    review_args(x, owned=True)
    x = yp.add_parser("playlist-move")
    x.add_argument("source_playlist_id")
    x.add_argument("destination_playlist_id")
    x.add_argument("item_id")
    review_args(x, owned=True)
    x = yp.add_parser("playlist-copy")
    x.add_argument("source_playlist_id")
    x.add_argument("destination_playlist_id")
    x.add_argument("item_id")
    x.set_defaults(copy_only=True)
    review_args(x, owned=True)
    x = yp.add_parser("rate")
    x.add_argument("video_id")
    x.add_argument("rating", choices=["like", "dislike", "none"])
    review_args(x, owned=True)

    return p


HANDLERS = {
    "status": cmd_status,
    "raw": cmd_raw,
    "gmail.list": cmd_gmail_list,
    "gmail.get": cmd_gmail_get,
    "gmail.labels": cmd_gmail_labels,
    "gmail.send": cmd_gmail_send,
    "gmail.draft": cmd_gmail_draft,
    "gmail.attach": cmd_gmail_attach,
    "gmail.modify": cmd_gmail_modify,
    "gmail.trash": cmd_gmail_trash,
    "gmail.untrash": cmd_gmail_untrash,
    "gmail.archive": cmd_gmail_archive,
    "gmail.batch": cmd_gmail_batch,
    "gmail.delete": cmd_gmail_delete,
    "gmail.label-create": cmd_gmail_label_create,
    "gmail.drafts": cmd_gmail_drafts,
    "gmail.draft-send": cmd_gmail_draft_send,
    "gmail.filters": cmd_gmail_filters,
    "gmail.vacation": cmd_gmail_vacation,
    "drive.about": cmd_drive_about,
    "drive.ls": cmd_drive_ls,
    "drive.download": cmd_drive_download,
    "drive.upload": cmd_drive_upload,
    "drive.mkdir": cmd_drive_mkdir,
    "drive.trash": cmd_drive_trash,
    "drive.untrash": cmd_drive_untrash,
    "drive.revisions": cmd_drive_revisions,
    "drive.comments": cmd_drive_comments,
    "drive.update": cmd_drive_update,
    "drive.info": cmd_drive_info,
    "drive.move": cmd_drive_move,
    "drive.cp": cmd_drive_cp,
    "drive.rename": cmd_drive_rename,
    "drive.share": cmd_drive_share,
    "drive.perms": cmd_drive_perms,
    "drive.unshare": cmd_drive_unshare,
    "cal.calendars": cmd_cal_calendars,
    "cal.events": cmd_cal_events,
    "cal.create": cmd_cal_create,
    "cal.delete": cmd_cal_delete,
    "cal.get": cmd_cal_get,
    "cal.update": cmd_cal_update,
    "cal.quick": cmd_cal_quick,
    "cal.create-calendar": cmd_cal_create_calendar,
    "cal.acl": cmd_cal_acl,
    "tasks.lists": cmd_tasks_lists,
    "tasks.list": cmd_tasks_list,
    "tasks.add": cmd_tasks_add,
    "tasks.done": cmd_tasks_done,
    "tasks.edit": cmd_tasks_edit,
    "docs.get": cmd_docs_get,
    "docs.create": cmd_docs_create,
    "docs.append": cmd_docs_append,
    "sheets.get": cmd_sheets_get,
    "sheets.update": cmd_sheets_update,
    "sheets.append": cmd_sheets_append,
    "sheets.create": cmd_sheets_create,
    "sheets.tabs": cmd_sheets_tabs,
    "sheets.add-tab": cmd_sheets_add_tab,
    "sheets.rename-tab": cmd_sheets_rename_tab,
    "slides.get": cmd_slides_get,
    "slides.create": cmd_slides_create,
    "slides.add-slide": cmd_slides_add_slide,
    "slides.replace": cmd_slides_replace,
    "slides.thumb": cmd_slides_thumb,
    "contacts.list": cmd_contacts_list,
    "contacts.search": cmd_contacts_search,
    "contacts.add": cmd_contacts_add,
    "contacts.update": cmd_contacts_update,
    "contacts.other": cmd_contacts_other,
    "forms.get": cmd_forms_get,
    "forms.create": cmd_forms_create,
    "forms.add-question": cmd_forms_add_question,
    "forms.accepting": cmd_forms_accepting,
    "postmaster.domains": cmd_postmaster_domains,
}


def main():
    args = build_parser().parse_args()
    if args.cmd in ("status", "raw"):
        key = args.cmd
    else:
        key = args.cmd + "." + args.sub
    if args.cmd == "yt":
        die("YouTube API access is disabled here; use Ego Lite through Laya")
    if args.cmd == "raw" and args.service in {"youtube", "youtubeAnalytics"}:
        die("YouTube API access is disabled here; use Ego Lite through Laya")
    reviewed_writes = {"yt.subscribe", "yt.unsubscribe", "yt.playlist-create", "yt.playlist-add",
                       "yt.playlist-update", "yt.playlist-delete", "yt.playlist-remove",
                       "yt.playlist-reorder", "yt.playlist-move", "yt.playlist-copy", "yt.rate"}
    if (key in reviewed_writes and getattr(args, "confirm", False)
            and not getattr(args, "review_token", None)):
        die("--confirm also requires the reviewToken from the exact preview")
    fn = HANDLERS.get(key)
    if fn is None:
        die("unknown command: %s" % key)
    fn(args)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except Exception:
            pass
        os._exit(0)
    except KeyboardInterrupt:
        sys.exit(130)
