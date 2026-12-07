#!/usr/bin/env python3
"""Laya-selected, read-only Ego Lite executor for a user-supplied public URL.

The executor is intentionally read-only. It inspects the current page, lets the
local Laya selector choose between reading the page and opening a visible link
on the same origin, validates that choice against the offered action set, then
checks URL/title/snapshot read-back. Account mutations stay in their separately
reviewed app flows and cannot be authorized by model confidence.
"""
from __future__ import annotations

import argparse
import contextlib
import ipaddress
import json
import os
import posixpath
import re
import secrets
import socket
import subprocess
import sys
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
APP_ROOT = HERE.parents[2]
EGO_ROOT = APP_ROOT / "vendor-skills" / "ego-browser"
DRIVER_PATH = HERE / "laya_driver.py"
MAX_LINKS = 30
MAX_SNAPSHOT = 40_000
BLOCKED_ACTION_TEXT = re.compile(
    r"\b(subscribe|unsubscribe|follow|unfollow|like|dislike|comment|post|publish|delete|remove|"
    r"create|rename|edit|update|save|submit|pay|payment|buy|checkout|add[\s_-]+to[\s_-]+cart|place[\s_-]+(?:your[\s_-]+)?order|order[\s_-]+now|book[\s_-]+now|reserve[\s_-]+now|purchase|not interested|recommend|"
    r"log in|sign in|log out|sign out|archive|trash|approve|confirm|cancel|disable|enable|"
    r"revoke|disconnect|connect|invite|join|leave|accept|reject)\b", re.I)


def _normalize_scan_text(value: str) -> str:
    nfkc = unicodedata.normalize("NFKC", str(value or ""))
    visible = "".join(ch for ch in nfkc if unicodedata.category(ch) != "Cf")
    return re.sub(r"[_\s]+", " ", visible).strip()


def _looks_like_browser_ipv4(host: str) -> bool:
    """Catch WHATWG/Chromium numeric IPv4 spellings outside ipaddress syntax."""
    tail = host.rstrip(".").rsplit(".", 1)[-1].lower()
    return bool(re.fullmatch(r"[0-9]+", tail) or re.fullmatch(r"0x[0-9a-f]*", tail))


def public_url(raw: str) -> str:
    if not isinstance(raw, str) or len(raw) > 2048:
        raise ValueError("URL is empty or too long")
    value = raw.strip()
    if "://" not in value:
        value = "https://" + value
    try:
        parsed = urllib.parse.urlsplit(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except ValueError:
        raise ValueError("URL is malformed") from None
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise ValueError("Only public HTTPS URLs without credentials are allowed")
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise ValueError("URL hostname is malformed") from None
    # YouTube uses this path to leave its origin. Refuse the wrapper before navigation.
    if host == "youtube.com" or host.endswith(".youtube.com"):
        path = urllib.parse.unquote(parsed.path).replace("\\", "/")
        if posixpath.normpath(path).lstrip("/").casefold() == "redirect":
            raise ValueError("YouTube outbound redirects are not browser read targets")
    local_suffixes = (".localhost", ".local", ".internal", ".test", ".invalid", ".example",
                      ".home", ".lan", ".intranet", ".onion")
    if (port not in (None, 443) or host in {"localhost", "localhost.localdomain"}
            or host.endswith(local_suffixes) or ("." not in host and ":" not in host)):
        raise ValueError("Local, nonstandard-port or private URLs are not allowed")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise ValueError("Private and reserved IP URLs are not allowed")
    if address is None:
        if ":" in host:
            raise ValueError("Malformed IP URL") from None
        if _looks_like_browser_ipv4(host):
            raise ValueError("Noncanonical numeric IP URLs are not allowed") from None
        if len(host) > 253 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                                  for label in host.split(".")):
            raise ValueError("URL hostname is malformed")
    host_for_url = f"[{host}]" if ":" in host else host
    netloc = host_for_url + (f":{port}" if port not in (None, 443) else "")
    return urllib.parse.urlunsplit(("https", netloc, parsed.path or "/", parsed.query, ""))


def assert_public_dns(raw_url: str, *, resolver: Callable[..., list] | None = None) -> None:
    """Reject public-looking names whose current A/AAAA answers are nonpublic."""
    parsed = urllib.parse.urlsplit(public_url(raw_url))
    host = parsed.hostname or ""
    try:
        ipaddress.ip_address(host)
        return  # public_url already checked IP literals
    except ValueError:
        pass
    try:
        rows = (resolver or socket.getaddrinfo)(host, parsed.port or 443, type=socket.SOCK_STREAM)
        addresses = {str(row[4][0]).split("%", 1)[0] for row in rows if len(row) > 4 and row[4]}
        if not addresses:
            raise ValueError
        if any(not ipaddress.ip_address(address).is_global for address in addresses):
            raise ValueError
    except Exception:
        raise ValueError("URL hostname does not resolve exclusively to public IP addresses") from None


def link_candidates(links: list[dict], origin: str) -> list[dict]:
    """Keep only visible, same-origin HTTPS links with read-like labels."""
    from laya_driver import INJECTION_RE, WRITE_ACTION_RE

    keep = []
    for row in links if isinstance(links, list) else []:
        if not isinstance(row, dict):
            continue
        label = " ".join(str(row.get("text") or "").split())[:180]
        scan_label = _normalize_scan_text(label)
        try:
            href = public_url(str(row.get("href") or ""))
            parsed = urllib.parse.urlsplit(href)
        except ValueError:
            continue
        scan_url = _normalize_scan_text(urllib.parse.unquote(parsed.path + " " + parsed.query))
        if (parsed.netloc.lower() != origin.lower() or not scan_label
                or BLOCKED_ACTION_TEXT.search(scan_label) or WRITE_ACTION_RE.search(scan_label) or INJECTION_RE.search(scan_label)
                or BLOCKED_ACTION_TEXT.search(scan_url) or WRITE_ACTION_RE.search(scan_url) or INJECTION_RE.search(scan_url)):
            continue
        keep.append({"label": scan_label[:180], "href": href})
        if len(keep) >= MAX_LINKS:
            break
    return keep


def choose_read_action(goal: str, snapshot: str, links: list[dict], *, agent: Any = None) -> tuple[dict, dict]:
    from laya_driver import EGO_STOP_RE, INJECTION_RE, decide_ego_step, normalize_text

    offers = [{"kind": "read_page", "candidate": "[0: read the current page]", "label": "Read the current page", "href": None}]
    for index, row in enumerate(links[:MAX_LINKS], 1):
        offers.append({"kind": "open_link", "candidate": f"[{index}: open visible page link {row['label']}]",
                       "label": row["label"], "href": row["href"]})
    stop = "[stop_and_ask_human]"
    state_text = normalize_text(snapshot[:MAX_SNAPSHOT])
    if EGO_STOP_RE.search(state_text) or INJECTION_RE.search(state_text):
        choice = decide_ego_step(goal, state_text,
                                 [item["candidate"] for item in offers] + [stop],
                                 allow_writes=False, agent=agent)
        return {"kind": "stop", "reason": choice.get("decision_source", "safety_stop")}, choice
    goal_text = normalize_text(goal).casefold()
    if re.search(r"\b(?:do\s+not|don['’]t|never|avoid|without)\s+(?:\w+\s+){0,3}"
                 r"(?:read(?:ing)?|review(?:ing)?|summariz(?:e|ing)|inspect(?:ing)?)\b", goal_text):
        return {"kind": "stop", "reason": "A requested read is explicitly excluded."}, {
            "action": stop, "confidence": None, "decision_source": "rule:negated_target",
            "escalate_to_llm": True}
    explicitly_reads_current_page = (re.search(r"\b(read|review|summarize|inspect)\b.*\b(page)\b", goal_text)
                                     and not re.search(r"\b(subscribe|unsubscribe|create|delete|remove|send|publish|change|update)\b", goal_text))
    if explicitly_reads_current_page:
        return offers[0], {"action": offers[0]["candidate"], "confidence": None,
                           "decision_source": "rule:read_current_page", "escalate_to_llm": False}
    choice = decide_ego_step(goal, state_text,
                             [item["candidate"] for item in offers] + [stop], allow_writes=False, agent=agent)
    if choice.get("decision_source") in {"rule:write_gate", "rule:negated_target"}:
        return {"kind": "stop", "reason": "The requested action could not be selected safely."}, choice
    if choice.get("escalate_to_llm") is True:
        return {"kind": "stop", "reason": "Laya could not safely choose a read action."}, choice
    selected = next((item for item in offers if item["candidate"] == choice.get("action")), None)
    if selected is None:
        return {"kind": "stop", "reason": "Laya did not return one of the validated read actions."}, choice
    return selected, choice


def _script(action: str, data: dict) -> str:
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    query_helper = r'''
const sameSearch = (a, b) => {
  if (a.search === b.search) return true;
  if (!['youtube.com', 'www.youtube.com'].includes(a.hostname) || a.hostname !== b.hostname ||
      a.pathname !== '/watch' || b.pathname !== '/watch') return false;
  const normalize = url => {
    const pairs = [...url.searchParams.entries()];
    if (new Set(pairs.map(pair => pair[0])).size !== pairs.length) return null;
    return pairs.map(([key, value]) => [key, key === 't' && /^\d+s?$/.test(value) ? value.replace(/s$/, '') : value])
      .sort((x, y) => x[0].localeCompare(y[0]) || x[1].localeCompare(y[1]));
  };
  const left = normalize(a), right = normalize(b);
  return left !== null && right !== null && JSON.stringify(left) === JSON.stringify(right);
};
'''
    handoff_guard = r'''
const blockedHandoff = async () => {
  const host = new URL(input.url).hostname.toLowerCase();
  if (!(host === 'youtube.com' || host.endsWith('.youtube.com') || host === 'youtu.be')) return '';
  try {
    const spaces = await listTaskSpaces();
    if (!Array.isArray(spaces)) return 'handoff_state_unavailable';
    const pending = spaces.some(s => s && typeof s.name === 'string' &&
      (s.name.startsWith('Personal Crew · YouTube ') || s.name.startsWith('Personal Crew · Laya YouTube · ') || s.name === 'Personal Crew · Laya read') &&
      s.ownership !== 'agent');
    return pending ? 'youtube_handoff_pending' : '';
  } catch (_) { return 'handoff_state_unavailable'; }
};
const handoffBlock = await blockedHandoff();
if (handoffBlock) {
  console.log(JSON.stringify({ok: false, phase: PHASE, receipt_nonce: input.receiptNonce, error: handoffBlock}));
} else {
'''
    if action == "inspect":
        body = r'''
const input = INPUT;
const task = await taskSpace(input.spaceName);
const page = task.page("p1");
try {
  await reuseOrGoto(page, input.url, {timeout: 30_000, waitUntil: "domcontentloaded"});
  const currentUrl = await page.url();
  const target = new URL(input.url);
  const actual = new URL(currentUrl);
  const normalizedPath = path => path.replace(/\/+$/, "") || "/";
  if (actual.origin !== target.origin || normalizedPath(actual.pathname) !== normalizedPath(target.pathname) ||
      !sameSearch(actual, target)) throw new Error("navigation left the requested public page");
  await page.waitForLoadState("domcontentloaded", {timeout: 20_000});
  const title = await page.title();
  const snapshot = await page.snapshot({scope: "only_within_viewport"});
  const links = await page.evaluate(() => [...document.querySelectorAll("a[href]")]
    .filter(a => { const r = a.getBoundingClientRect(); const s = getComputedStyle(a);
      return r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 &&
        r.top < innerHeight && r.left < innerWidth && s.visibility !== "hidden" && s.display !== "none" &&
        (typeof a.checkVisibility !== "function" || a.checkVisibility({opacityProperty: true, visibilityProperty: true})); })
    .slice(0, 100).map(a => ({text: (a.innerText || a.getAttribute("aria-label") || "").trim(), href: a.href})));
  if (typeof snapshot !== "string") throw new Error("page snapshot unavailable");
  console.log(JSON.stringify({ok: true, phase: "inspect", receipt_nonce: input.receiptNonce, space_id: task.spaceId, current_url: currentUrl,
    origin: target.origin, title, snapshot, links}));
  // Keep the space Agent-owned while local Laya chooses and verifies a read.
} catch (error) {
  console.log(JSON.stringify({ok: false, phase: "inspect", receipt_nonce: input.receiptNonce,
    error: String(error && error.name || "Error").slice(0, 60)}));
  await task.finish({keep: []});
}
'''.replace("INPUT", encoded)
    elif action == "verify_read":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
const page = task.page("p1");
let before = "";
let currentUrl = "";
let title = "";
let snapshot = "";
let opened = false;
let failure = "";
try {
  before = await page.url();
  const normalizedPath = path => path.replace(/\/+$/, "") || "/";
  const expected = new URL(input.expectedUrl);
  const beforeUrl = new URL(before);
  if (beforeUrl.origin !== expected.origin || normalizedPath(beforeUrl.pathname) !== normalizedPath(expected.pathname) ||
      !sameSearch(beforeUrl, expected)) {
    failure = "page_changed_before_readback";
  } else if (input.href) {
    const link = new URL(input.href);
    if (link.origin !== input.expectedOrigin || link.protocol !== "https:") {
      failure = "unvalidated_link_refused";
    } else {
      await page.goto(input.href, {timeout: 30_000, waitUntil: "domcontentloaded"});
      opened = true;
    }
  }
  if (!failure) {
    await page.waitForLoadState("domcontentloaded", {timeout: 20_000});
    currentUrl = await page.url();
    title = await page.title();
    const actual = new URL(currentUrl);
    const target = new URL(input.href || input.expectedUrl);
    if (actual.origin !== input.expectedOrigin) failure = "origin_mismatch";
    else if (actual.origin !== target.origin || normalizedPath(actual.pathname) !== normalizedPath(target.pathname) || !sameSearch(actual, target))
      failure = "target_mismatch";
    if (!failure && input.libraryScroll === true) {
      if (!['youtube.com', 'www.youtube.com'].includes(actual.hostname) ||
          !['/feed/playlists', '/feed/channels'].includes(normalizedPath(actual.pathname)) || actual.search || input.href) {
        failure = 'library_scroll_target_refused';
      } else {
        const viewport = await page.evaluate(() => ({x: Math.floor(innerWidth / 2), y: Math.floor(innerHeight / 2)}));
        await page.mouse.move(viewport.x, viewport.y, {label: 'Focus YouTube library'});
        await page.mouse.wheel(0, 600, {label: 'Reveal more library cards'});
      }
    }
    if (!failure && ['youtube.com', 'www.youtube.com'].includes(actual.hostname) &&
        /^\/(?:@[A-Za-z0-9._-]{3,30}|channel\/UC[A-Za-z0-9_-]{22})\/videos\/?$/.test(actual.pathname)) {
      // DOMContentLoaded can precede the channel's asynchronously rendered
      // video cards. A timeout is not proof of an empty channel; the caller
      // will still reject an empty extraction rather than advance its scan.
      let cardsReady = false;
      try { await page.waitForSelector('ytd-rich-item-renderer a[href*="/watch?v="], ytd-grid-video-renderer a[href*="/watch?v="]',
              {state: 'visible', timeout: 10000}); cardsReady = true; } catch (_) {}
      if (cardsReady) {
        const viewport = await page.evaluate(() => ({x: Math.floor(innerWidth / 2), y: Math.floor(innerHeight / 2)}));
        await page.mouse.move(viewport.x, viewport.y, {label: "Focus channel videos"});
        await page.mouse.wheel(0, 320, {label: "Reveal visible video titles"});
      }
    }
    if (!failure && actual.hostname === "www.youtube.com" &&
        /^\/(?:@[A-Za-z0-9._-]{3,30}|channel\/UC[A-Za-z0-9_-]{22})\/shorts\/?$/.test(actual.pathname)) {
      const viewport = await page.evaluate(() => ({x: Math.floor(innerWidth / 2), y: Math.floor(innerHeight / 2)}));
      await page.mouse.move(viewport.x, viewport.y, {label: "Focus channel Shorts"});
      await page.mouse.wheel(0, 420, {label: "Reveal visible Short titles"});
    }
    if (!failure) {
      snapshot = await page.snapshot({scope: "only_within_viewport"});
      currentUrl = await page.url();
      const after = new URL(currentUrl);
      if (after.origin !== target.origin || normalizedPath(after.pathname) !== normalizedPath(target.pathname) || !sameSearch(after, target))
        failure = "page_changed_after_scroll";
    }
  }
} catch (error) {
  failure = "browser_error:" + String(error && error.name || "Error").slice(0, 40);
} finally {
  let verified = !failure && typeof snapshot === "string";
  const youtubeRows = verified ? await page.evaluate(() => {
    if (!/(^|\.)youtube\.com$/i.test(location.hostname)) return [];
    const visible = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 &&
        r.top < innerHeight && r.left < innerWidth && s.visibility !== "hidden" && s.display !== "none"; };
    const selector = "ytd-video-renderer, ytd-rich-item-renderer, ytd-grid-video-renderer, ytd-playlist-video-renderer, ytd-playlist-renderer, ytd-grid-playlist-renderer, ytd-channel-renderer, yt-lockup-view-model";
    const nodes = [...document.querySelectorAll(selector)];
    const rows = [];
    for (const node of nodes) {
      if (!visible(node) || node.querySelector(selector)) continue;
      const anchors = [...node.querySelectorAll("a[href]")].filter(visible);
      const video = anchors.find(a => /\/watch\?[^#]*\bv=[A-Za-z0-9_-]{11}(?:[&#]|$)/.test(a.href)
        || /\/shorts\/[A-Za-z0-9_-]{11}(?:[/?#]|$)/.test(a.href));
      const playlist = anchors.find(a => /\/playlist\?[^#]*\blist=[A-Za-z0-9_-]{2,64}/.test(a.href));
      const channel = anchors.find(a => /\/(channel\/UC[A-Za-z0-9_-]{22}|@[A-Za-z0-9._-]{3,30})(?:\/|$)/.test(new URL(a.href).pathname));
      const playlistCard = node.matches("ytd-playlist-renderer, ytd-grid-playlist-renderer") ||
        location.pathname.replace(/\/+$/, '') === '/feed/playlists';
      const primary = playlistCard ? (playlist || video) : (video || playlist || channel);
      if (!primary) continue;
      const kind = playlistCard && playlist ? "playlist" : primary === video ? "video" : primary === playlist ? "playlist" : "channel";
      const titleEl = node.querySelector("#video-title, #channel-title, #title, .ytLockupMetadataViewModelTitle, .shortsLockupViewModelHostOutsideMetadataEndpoint");
      const title = ((titleEl && visible(titleEl) ? (titleEl.innerText || titleEl.textContent) : "") || primary.getAttribute("aria-label") || primary.textContent || "").replace(/\s+/g, " ").trim();
      if (!title || /^\d{1,3}:\d{2}(?::\d{2})?$/.test(title)) continue;
      const meta = node.querySelector("#metadata-line, #metadata, #video-info, yt-content-metadata-view-model")?.innerText || "";
      const channelEl = node.querySelector("#channel-name, ytd-channel-name, #byline");
      const descEl = node.querySelector("#description-text, #description");
      rows.push({kind, title,
        url: primary.href, channel: (channelEl?.innerText || "").replace(/\s+/g, " ").trim() || null,
        metadata: meta.replace(/\s+/g, " ").trim().slice(0, 500) || null,
        description: (descEl?.innerText || "").replace(/\s+/g, " ").trim().slice(0, 1200) || null});
      if (rows.length >= 25) break;
    }
    return rows;
  }).catch(() => { failure = "page_extraction_failed"; verified = false; return []; }) : [];
  const youtubeSubscription = verified ? await page.evaluate(() => {
    if (!['youtube.com', 'www.youtube.com'].includes(location.hostname) ||
        !/^\/(?:@[A-Za-z0-9._-]{3,30}|channel\/UC[A-Za-z0-9_-]{22})\/videos\/?$/.test(location.pathname)) return null;
    const selector = 'ytd-c4-tabbed-header-renderer ytd-subscribe-button-renderer button, ' +
      'ytd-page-header-renderer yt-subscribe-button-view-model button, yt-page-header-view-model yt-subscribe-button-view-model button';
    const controls = [...document.querySelectorAll(selector)].filter(el => {
      const r = el.getBoundingClientRect(), s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth &&
        s.display !== 'none' && s.visibility !== 'hidden' &&
        (typeof el.checkVisibility !== 'function' || el.checkVisibility({opacityProperty: true, visibilityProperty: true}));
    }).map(el => (el.innerText || '').replace(/\s+/g, ' ').trim());
    return controls.length === 1 && ['Subscribe', 'Subscribed'].includes(controls[0]) ? controls[0] : null;
  }).catch(() => null) : null;
  const youtubeSelectedTabs = verified ? await page.evaluate(() => {
    if (!['youtube.com', 'www.youtube.com'].includes(location.hostname) ||
        !/^\/(?:@[A-Za-z0-9._-]{3,30}|channel\/UC[A-Za-z0-9_-]{22})\/(?:videos|shorts|streams)\/?$/.test(location.pathname)) return null;
    return [...document.querySelectorAll('yt-tab-shape[role="tab"][aria-selected="true"]')]
      .map(el => (el.getAttribute('tab-title') || el.innerText || '').trim()).filter(Boolean).slice(0, 20);
  }).catch(() => null) : null;
  if (verified) {
    try {
      currentUrl = await page.url();
      const afterExtraction = new URL(currentUrl), target = new URL(input.href || input.expectedUrl);
      const norm = path => path.replace(/\/+$/, '') || '/';
      if (afterExtraction.origin !== target.origin || norm(afterExtraction.pathname) !== norm(target.pathname) || !sameSearch(afterExtraction, target)) {
        failure = 'page_changed_during_extraction'; verified = false;
      }
    } catch (_) { failure = 'page_changed_during_extraction'; verified = false; }
  }
  console.log(JSON.stringify({ok: verified, phase: "verify_read", receipt_nonce: input.receiptNonce,
    prior_url: before, current_url: currentUrl, title, snapshot, opened_link: opened,
    youtube_rows: youtubeRows, youtube_subscription_control: youtubeSubscription, youtube_selected_tabs: youtubeSelectedTabs,
    verified, failure: failure || null}));
  // Python screens the read-back locally before it either finishes or hands off the space.
}
'''.replace("INPUT", encoded)
    elif action == "youtube_native_quiescence":
        body = r'''
const input=INPUT;
let ok=false,count=-1;
try {
 const spaces=await listTaskSpaces();
 if(!Array.isArray(spaces))throw new Error('spaces_unavailable');
 count=spaces.filter(s=>s&&s.name===input.operationSpace).length;
 ok=count===0;
}catch(_){}
console.log(JSON.stringify({ok,phase:'youtube_native_quiescence',receipt_nonce:input.receiptNonce,count}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_probe":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
const page = task.page('p1');
let failure = '', snapshot = '', observation = null, currentUrl = '';
try {
  const expected = new URL(input.expectedUrl), before = new URL(await page.url());
  if (expected.origin !== 'https://www.youtube.com' || before.href !== expected.href)
    throw new Error('youtube_target_changed');
  await page.waitForSelector('button[aria-label="Account menu"]', {state:'visible', timeout:10000});
  const beforeSnap = String(await page.snapshot({scope:'only_within_viewport'}));
  const refs = [...beforeSnap.matchAll(/button "Account menu" \[ref=(\d+)/g)];
  if (refs.length !== 1) throw new Error('account_control_ambiguous');
  await page.click('@' + refs[0][1], {timeout:5000, label:'Inspect signed-in account'});
  await page.waitForSelector('ytd-active-account-header-renderer', {state:'visible', timeout:10000});
  snapshot = String(await page.snapshot({scope:'only_within_viewport'}));
  observation = await page.evaluate(({kind}) => {
    const visible = e => { const r=e.getBoundingClientRect(), s=getComputedStyle(e);
      return !!(r.width && r.height && s.visibility !== 'hidden' && s.display !== 'none' &&
        (typeof e.checkVisibility !== 'function' || e.checkVisibility({opacityProperty:true, visibilityProperty:true}))); };
    const accounts = [...document.querySelectorAll('ytd-active-account-header-renderer')].filter(visible);
    const handles = accounts.length === 1 ? accounts[0].innerText.split('\n').map(x=>x.trim()).filter(x=>/^@[A-Za-z0-9._-]{3,30}$/.test(x)) : [];
    const headers = [...document.querySelectorAll('yt-page-header-view-model')].filter(visible);
    if (handles.length !== 1 || headers.length !== 1) return null;
    const header = headers[0];
    if (kind === 'channel') {
      const buttons = [...header.querySelectorAll('yt-subscribe-button-view-model button,ytd-subscribe-button-renderer button')].filter(visible);
      const titles = [...header.querySelectorAll('h1')].filter(visible).map(x=>x.innerText.trim()).filter(Boolean);
      const state = buttons.length === 1 ? (buttons[0].innerText || '').trim() : '';
      return titles.length === 1 && ['Subscribe','Subscribed'].includes(state)
        ? {account:handles[0],label:titles[0],state} : null;
    }
    if (kind === 'playlist' || kind === 'playlist_items') {
      const titles = [...header.querySelectorAll('h1')].filter(visible).map(x=>x.innerText.trim()).filter(Boolean);
      const text = header.innerText || '';
      const privateVisible = /(?:^|[\n•])\s*Private\s*(?:[\n•]|$)/i.test(text);
      if (kind === 'playlist_items') {
        const owner = [...header.querySelectorAll('a[href]')].filter(visible)
          .map(a => new URL(a.href).pathname.toLowerCase()).filter(x => x === '/' + handles[0].toLowerCase());
        const counts = [...text.matchAll(/(?:^|[\n•])\s*(\d+)\s+videos?\s*(?:[\n•]|$)/gi)];
        const rows = [...document.querySelectorAll('ytd-playlist-video-renderer')].filter(visible);
        const emptyHeader = /(?:^|[\n•])\s*No videos\s*(?:[\n•]|$)/i.test(text);
        const emptyMessages = [...document.querySelectorAll('ytd-message-renderer #message')].filter(visible)
          .filter(e => (e.innerText || '').trim() === 'There are no videos in this playlist yet');
        const countVerified = rows.length > 0 && counts.length === 1 && !emptyHeader && Number(counts[0][1]) === rows.length;
        const emptyVerified = counts.length === 0 && emptyHeader && rows.length === 0 && emptyMessages.length === 1;
        const ids = rows.map(row => [...new Set([...row.querySelectorAll('a[href]')].map(a => {
          try { const u=new URL(a.href); return u.pathname === '/watch' ? u.searchParams.get('v') : null; } catch (_) { return null; }
        }).filter(x => /^[A-Za-z0-9_-]{11}$/.test(x || '')))]);
        const flat = ids.map(x => x[0]);
        if (titles.length !== 1 || !privateVisible || owner.length !== 1 || (!countVerified && !emptyVerified) ||
            rows.length > 100 || ids.some(x => x.length !== 1) ||
            new Set(flat).size !== flat.length) return null;
        return {account:handles[0],label:titles[0],state:{title:titles[0],privacy:'private',video_ids:flat}};
      }
      return titles.length === 1 && privateVisible
        ? {account:handles[0],label:titles[0],state:{title:titles[0],privacy:'private'}} : null;
    }
    return null;
  }, {kind:input.kind});
  currentUrl = await page.url();
  if (currentUrl !== expected.href) throw new Error('youtube_target_changed');
  if (!observation) throw new Error('youtube_account_or_target_unverified');
} catch (error) { failure = String(error && error.message || 'probe_failed').slice(0,80); }
console.log(JSON.stringify({ok:!failure, phase:'youtube_native_probe', receipt_nonce:input.receiptNonce,
  current_url:currentUrl, observation, snapshot, failure:failure || null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_subscribe":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
const page = task.page('p1');
let failure='', snapshot='', dispatched=false;
try {
  if ((await page.url()) !== input.expectedUrl) throw new Error('target_changed');
  const check = await page.evaluate(({intent}) => {
    const visible=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.display!=='none'&&s.visibility!=='hidden'&&(typeof e.checkVisibility!=='function'||e.checkVisibility({opacityProperty:true,visibilityProperty:true})));};
    const a=[...document.querySelectorAll('ytd-active-account-header-renderer')].filter(visible);
    const h=[...document.querySelectorAll('yt-page-header-view-model')].filter(visible);
    if(a.length!==1||h.length!==1) return null;
    const accounts=a[0].innerText.split('\n').map(x=>x.trim()).filter(x=>/^@[A-Za-z0-9._-]{3,30}$/.test(x));
    const names=[...h[0].querySelectorAll('h1')].filter(visible).map(x=>x.innerText.trim());
    const buttons=[...h[0].querySelectorAll('yt-subscribe-button-view-model button,ytd-subscribe-button-renderer button')].filter(visible);
    if(accounts.length!==1||accounts[0]!==intent.account||names.length!==1||names[0]!==intent.target_label||buttons.length!==1||buttons[0].innerText.trim()!==intent.current)return null;
    return buttons[0].getAttribute('aria-label');
  }, {intent:input.intent});
  if (!check || !['subscribe','unsubscribe'].includes(input.intent.action)) throw new Error('precondition_changed');
  const menuSnap=String(await page.snapshot({scope:'only_within_viewport'}));
  const menus=[...menuSnap.matchAll(/button "Account menu" \[ref=(\d+)/g)];
  if(menus.length!==1)throw new Error('account_control_ambiguous');
  await page.click('@'+menus[0][1], {timeout:5000,label:'Close account menu'});
  snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
  const matches=snapshot.split('\n').filter(l=>l.includes('button '+JSON.stringify(check)+' [ref='));
  if(matches.length!==1)throw new Error('subscribe_control_ambiguous');
  const ref=matches[0].match(/\[ref=(\d+)/);
  if(!ref || (await page.url())!==input.expectedUrl)throw new Error('target_changed');
  dispatched=input.intent.action==='subscribe';
  await page.click('@'+ref[1], {timeout:5000,label:'Open exact reviewed channel subscription control'});
  await page.waitForTimeout(1000);
  snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
} catch(error){failure=String(error&&error.message||'subscribe_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_subscribe',receipt_nonce:input.receiptNonce,
  dispatched,failure:failure||null,snapshot}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_unsubscribe_menu":
        body = r'''
const input=INPUT;const task=await taskSpace(Number(input.spaceId));const page=task.page('p1');let failure='',snapshot='';
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 const lines=String(await page.snapshot({scope:'only_within_viewport'})).split('\n');
 const indices=lines.map((l,i)=>l.includes('text "Unsubscribe"')?i:-1).filter(i=>i>=0);
 if(indices.length!==1)throw new Error('unsubscribe_menu_ambiguous');
 const refs=lines.slice(Math.max(0,indices[0]-3),indices[0]).filter(l=>l.includes('menuitem [ref=')).map(l=>l.match(/\[ref=(\d+)/)?.[1]).filter(Boolean);
 if(refs.length!==1)throw new Error('unsubscribe_menu_ambiguous');
 await page.click('@'+refs[0],{timeout:5000,label:'Open unsubscribe confirmation'});
 await page.waitForSelector('tp-yt-paper-dialog[role="dialog"]',{state:'visible',timeout:10000});
 snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
}catch(error){failure=String(error&&error.message||'menu_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_unsubscribe_menu',receipt_nonce:input.receiptNonce,snapshot,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_unsubscribe_confirm":
        body = r'''
const input=INPUT;const task=await taskSpace(Number(input.spaceId));const page=task.page('p1');let failure='',snapshot='',dispatched=false;
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 const s=String(await page.snapshot({scope:'only_within_viewport'}));
 const dialog=s.slice(s.lastIndexOf('dialog [ref='));
 if(!dialog.includes('text "Unsubscribe from"')||!dialog.includes('text '+JSON.stringify(input.intent.target_label)))throw new Error('confirmation_target_mismatch');
 const refs=[...dialog.matchAll(/button "Unsubscribe" \[ref=(\d+)/g)];
 if(refs.length!==1)throw new Error('confirmation_ambiguous');
 dispatched=true;
 await page.click('@'+refs[0][1],{timeout:5000,label:'Confirm reviewed unsubscribe'});
 await page.waitForTimeout(1000);snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
}catch(error){failure=String(error&&error.message||'confirmation_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_unsubscribe_confirm',receipt_nonce:input.receiptNonce,snapshot,dispatched,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_playlist_add_search":
        body = r'''
const input=INPUT, task=await taskSpace(Number(input.spaceId)), page=task.page('p1');
let snapshot='',failure='';
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 let s=String(await page.snapshot({scope:'only_within_viewport'}));
 let refs=[...s.matchAll(/button "Account menu" \[ref=(\d+)/g)];
 if(refs.length!==1)throw new Error('account_control_ambiguous');
 await page.click('@'+refs[0][1],{timeout:5000,label:'Close account menu'});
 const same=await page.evaluate(({intent})=>{
  const vis=e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.visibility!=='hidden'&&s.display!=='none'&&(typeof e.checkVisibility!=='function'||e.checkVisibility({opacityProperty:true,visibilityProperty:true})));};
  const rows=[...document.querySelectorAll('ytd-playlist-video-renderer')].filter(vis);
  const ids=rows.map(row=>[...new Set([...row.querySelectorAll('a[href]')].map(a=>{try{let u=new URL(a.href);return u.pathname==='/watch'?u.searchParams.get('v'):null}catch(_){return null}}).filter(x=>/^[A-Za-z0-9_-]{11}$/.test(x||'')))]);
  const headers=[...document.querySelectorAll('yt-page-header-view-model')].filter(vis);
  return headers.length===1 && (headers[0].innerText||'').includes(intent.target_label) && /(?:^|[\n•])\s*Private\s*(?:[\n•]|$)/i.test(headers[0].innerText||'') && ids.every(x=>x.length===1) && JSON.stringify(ids.map(x=>x[0]))===JSON.stringify(intent.current.video_ids);
 },{intent:input.intent});
 if(!same)throw new Error('playlist_rows_changed');
 s=String(await page.snapshot({scope:'full_page'}));refs=[...s.matchAll(/button "Add videos" \[ref=(\d+)/g)];
 if(refs.length!==1)throw new Error('add_control_ambiguous');
 await page.click('@'+refs[0][1],{timeout:5000,label:'Open exact private playlist picker'});
 await page.waitForSelector('input[placeholder="Search all of YouTube or paste URL"]',{state:'visible',timeout:15000});
 s=String(await page.snapshot({scope:'full_page'}));refs=[...s.matchAll(/comboboxgrouping "Search all of YouTube or paste URL" \[ref=(\d+)/g)];
 if(refs.length!==1)throw new Error('picker_search_ambiguous');
 const video=input.intent.proposed.video_ids.at(-1);
 await page.fill('@'+refs[0][1],'https://www.youtube.com/watch?v='+video,{timeout:5000});
 await page.press('@'+refs[0][1],'Enter',{timeout:5000});
 for(let attempt=0;attempt<15;attempt++){
  await page.waitForTimeout(1000);snapshot=String(await page.snapshot({scope:'full_page'}));
  if(snapshot.includes('Results from YouTube') && /listboxoption "[^"\n]*" \[ref=\d+/.test(snapshot))break;
 }
 if(!snapshot.includes('Results from YouTube') || !/listboxoption "[^"\n]*" \[ref=\d+/.test(snapshot))throw new Error('picker_results_unavailable');
}catch(error){failure=String(error&&error.message||'picker_search_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_add_search',receipt_nonce:input.receiptNonce,snapshot,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_playlist_add_select":
        body = r'''
const input=INPUT, task=await taskSpace(Number(input.spaceId)), page=task.page('p1');
let snapshot='',failure='';
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 const s=String(await page.snapshot({scope:'full_page'}));const i=s.indexOf('Results from YouTube');
 if(i<0)throw new Error('picker_results_missing');
 const refs=[...s.slice(i).matchAll(/listboxoption "[^"\n]*" \[ref=(\d+)/g)];
 if(refs.length!==1)throw new Error('picker_result_ambiguous');
 await page.click('@'+refs[0][1],{timeout:5000,label:'Select verified video in picker'});
 await page.waitForTimeout(500);snapshot=String(await page.snapshot({scope:'full_page'}));
 if(!snapshot.includes('text "1 selected"')||!snapshot.includes('button "Add videos 1 item"'))throw new Error('picker_selection_unverified');
}catch(error){failure=String(error&&error.message||'picker_selection_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_add_select',receipt_nonce:input.receiptNonce,snapshot,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action in {"youtube_native_playlist_add_identity", "youtube_native_playlist_add_confirm"}:
        body = r'''
const input=INPUT, task=await taskSpace(Number(input.spaceId)), page=task.page('p1'), commit=COMMIT;
let snapshot='',failure='',dispatched=false,session=null;
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 await page.evaluate(({nonce})=>{
  const frames=[...document.querySelectorAll('iframe')].filter(f=>{try{return new URL(f.src).origin==='https://docs.google.com'}catch(_){return false}});
  if(frames.length!==1)throw new Error('picker_frame_ambiguous');
  if(window.__pcPickerListener)window.removeEventListener('message',window.__pcPickerListener);
  window.__pcPickerEvidence=null;
  window.__pcPickerListener=e=>{if(e.origin==='https://docs.google.com'&&e.source===frames[0].contentWindow&&e.data&&e.data.pcNonce===nonce)window.__pcPickerEvidence=e.data.ok===true;};
  window.addEventListener('message',window.__pcPickerListener);
 },{nonce:input.receiptNonce});
 const targets=await task.cdp('Target.getTargets',{}, {timeout:10000});
 const frames=targets.targetInfos.filter(t=>{try{return t.type==='iframe'&&t.parentId===page.targetId&&new URL(t.url).origin==='https://docs.google.com'}catch(_){return false}});
 if(frames.length!==1)throw new Error('picker_frame_ambiguous');
 session=(await task.cdp('Target.attachToTarget',{targetId:frames[0].targetId,flatten:false},{timeout:10000})).sessionId;
 const args={video:input.intent.proposed.video_ids.at(-1),nonce:input.receiptNonce,selected:commit};
 const expression='('+((args)=>{
  const visible=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.display!=='none'&&s.visibility!=='hidden');};
  const options=[...document.querySelectorAll('[role="option"]')].filter(visible);
  let ok=false;
  if(options.length===1){const o=options[0],imgs=[...o.querySelectorAll('img')].filter(visible);if(imgs.length===1){try{const u=new URL(imgs[0].currentSrc||imgs[0].src);ok=u.protocol==='https:'&&u.hostname==='i.ytimg.com'&&u.pathname.startsWith('/vi/'+args.video+'/')&&o.getAttribute('aria-selected')===String(args.selected);}catch(_){}}}
  parent.postMessage({pcNonce:args.nonce,ok},'https://www.youtube.com');
 }).toString()+')('+JSON.stringify(args)+')';
 await task.cdp('Target.sendMessageToTarget',{sessionId:session,message:JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression,returnByValue:true}})},{timeout:10000});
 await page.waitForFunction(()=>window.__pcPickerEvidence!==null,null,{timeout:10000});
 const verified=await page.evaluate(()=>{const ok=window.__pcPickerEvidence===true;window.removeEventListener('message',window.__pcPickerListener);delete window.__pcPickerListener;delete window.__pcPickerEvidence;return ok;});
 await task.cdp('Target.detachFromTarget',{sessionId:session},{timeout:10000});session=null;
 if(!verified)throw new Error('picker_video_identity_unverified');
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 snapshot=String(await page.snapshot({scope:'full_page'}));
 if(commit){
  const refs=[...snapshot.matchAll(/button "Add videos 1 item" \[ref=(\d+)/g)];
  if(refs.length!==1||!snapshot.includes('text "1 selected"'))throw new Error('picker_selection_unverified');
  dispatched=true;await page.click('@'+refs[0][1],{timeout:5000,label:'Add exact reviewed video'});
  snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
 }
}catch(error){failure=String(error&&error.message||'picker_identity_failed').slice(0,80);}
finally{if(session)try{await task.cdp('Target.detachFromTarget',{sessionId:session},{timeout:10000})}catch(_){} }
console.log(JSON.stringify({ok:!failure,phase:PHASE,receipt_nonce:input.receiptNonce,snapshot,dispatched,failure:failure||null}));
'''.replace("INPUT", encoded).replace("COMMIT", "true" if action.endswith("confirm") else "false").replace("PHASE", json.dumps(action))
    elif action == "youtube_native_playlist_remove_menu":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId)), page = task.page('p1');
let snapshot='', failure='';
try {
 if ((await page.url()) !== input.expectedUrl) throw new Error('target_changed');
 // The prior account probe leaves its menu open; close it before inspecting the row.
 const s=String(await page.snapshot({scope:'only_within_viewport'}));
 const accounts=[...s.matchAll(/button "Account menu" \[ref=(\d+)/g)];
 if(accounts.length!==1) throw new Error('account_control_ambiguous');
 await page.click('@'+accounts[0][1],{timeout:5000,label:'Close account menu'});
 const verified=await page.evaluate(({intent})=>{
   const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.visibility!=='hidden'&&s.display!=='none'&&(typeof e.checkVisibility!=='function'||e.checkVisibility({opacityProperty:true,visibilityProperty:true})));};
   const rows=[...document.querySelectorAll('ytd-playlist-video-renderer')].filter(vis);
   const ids=rows.map(row=>[...new Set([...row.querySelectorAll('a[href]')].map(a=>{try{let u=new URL(a.href);return u.pathname==='/watch'?u.searchParams.get('v'):null}catch(_){return null}}).filter(x=>/^[A-Za-z0-9_-]{11}$/.test(x||'')))]);
   const target=intent.action==='playlist_move_top'?intent.proposed.video_ids[0]:intent.action==='playlist_move_bottom'?intent.proposed.video_ids.at(-1):intent.current.video_ids.find(id=>!intent.proposed.video_ids.includes(id));
   return !!target&&ids.every(x=>x.length===1)&&JSON.stringify(ids.map(x=>x[0]))===JSON.stringify(intent.current.video_ids)&&rows.filter((r,i)=>ids[i][0]===target&&r.querySelectorAll('button[aria-label="Action menu"]').length===1).length===1;
 },{intent:input.intent});
 if(!verified) throw new Error('playlist_rows_changed');
 const target=input.intent.action==='playlist_move_top'?input.intent.proposed.video_ids[0]:input.intent.action==='playlist_move_bottom'?input.intent.proposed.video_ids.at(-1):input.intent.current.video_ids.find(id=>!input.intent.proposed.video_ids.includes(id));
 const selector='ytd-playlist-video-renderer:has(a[href*="v='+target+'"] ) button[aria-label="Action menu"]';
 if(await page.evaluate(({selector})=>document.querySelectorAll(selector).length,{selector})!==1)throw new Error('item_control_ambiguous');
 await page.click(selector,{timeout:5000,label:'Open exact playlist video menu'});
 snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
} catch(error) { failure=String(error&&error.message||'menu_failed').slice(0,80); }
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_remove_menu',receipt_nonce:input.receiptNonce,snapshot,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_playlist_move_confirm":
        body = r'''
const input=INPUT, task=await taskSpace(Number(input.spaceId)), page=task.page('p1');
let snapshot='', failure='', dispatched=false;
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 const label=input.intent.action==='playlist_move_top'?'Move to top':input.intent.action==='playlist_move_bottom'?'Move to bottom':'';
 if(!label)throw new Error('invalid_move');
 const n=await page.evaluate(({label})=>{const v=e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.visibility!=='hidden'&&s.display!=='none');};return [...document.querySelectorAll('ytd-menu-service-item-renderer[role="menuitem"]')].filter(v).filter(e=>e.innerText.trim()===label).length;},{label});
 if(n!==1)throw new Error('move_control_ambiguous');
 const s=String(await page.snapshot({scope:'only_within_viewport'}));const menu=s.slice(s.lastIndexOf('menu [ref='));
 const i=menu.indexOf('text '+JSON.stringify(label));if(i<0)throw new Error('move_control_missing');
 const refs=[...menu.slice(0,i).matchAll(/menuitem \[ref=(\d+)\]/g)];if(!refs.length)throw new Error('move_control_missing');
 dispatched=true;await page.click('@'+refs[refs.length-1][1],{timeout:5000,label:'Move exact reviewed playlist video'});
 snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
}catch(error){failure=String(error&&error.message||'move_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_move_confirm',receipt_nonce:input.receiptNonce,snapshot,dispatched,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_playlist_remove_confirm":
        body = r'''
const input=INPUT, task=await taskSpace(Number(input.spaceId)), page=task.page('p1');
let snapshot='', failure='', dispatched=false;
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 // The click receipt may arrive before YouTube has populated the menu.
 // Wait for the exact visible label, then independently require uniqueness.
 await page.waitForFunction(({title})=>{
  const v=e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.visibility!=='hidden'&&s.display!=='none');};
  return [...document.querySelectorAll('ytd-menu-service-item-renderer[role="menuitem"]')].filter(v).some(e=>e.innerText.trim().replace(/\s+/g,' ')==='Remove from '+title);
 },{title:input.intent.target_label},{timeout:10000});
 const match=await page.evaluate(({title})=>{
  const v=e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.visibility!=='hidden'&&s.display!=='none');};
  return [...document.querySelectorAll('ytd-menu-service-item-renderer[role="menuitem"]')].filter(v).filter(e=>e.innerText.trim().replace(/\s+/g,' ')==='Remove from '+title).length;
 },{title:input.intent.target_label});
 if(match!==1)throw new Error('remove_control_ambiguous');
 const s=String(await page.snapshot({scope:'only_within_viewport'}));
 const menu=s.slice(s.lastIndexOf('menu [ref='));
 const i=menu.indexOf('text "Remove from"');
 if(i<0 || !menu.slice(i).startsWith('text "Remove from"\n'))throw new Error('remove_control_missing');
 const titleLine=menu.slice(i).split('\n')[1].trim();
 if(titleLine!=='text '+JSON.stringify(input.intent.target_label))throw new Error('playlist_label_changed');
 const refs=[...menu.slice(0,i).matchAll(/menuitem \[ref=(\d+)\]/g)];
 if(!refs.length)throw new Error('remove_control_missing');
 dispatched=true; await page.click('@'+refs[refs.length-1][1],{timeout:5000,label:'Remove exact reviewed video'});
 snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
} catch(error) { failure=String(error&&error.message||'remove_failed').slice(0,80); }
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_remove_confirm',receipt_nonce:input.receiptNonce,snapshot,dispatched,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_playlist_edit":
        body = r'''
const input=INPUT;const task=await taskSpace(Number(input.spaceId));const page=task.page('p1');let failure='',snapshot='';
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 const ok=await page.evaluate(({intent})=>{
  const visible=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.display!=='none'&&s.visibility!=='hidden'&&(typeof e.checkVisibility!=='function'||e.checkVisibility({opacityProperty:true,visibilityProperty:true})));};
  const a=[...document.querySelectorAll('ytd-active-account-header-renderer')].filter(visible),h=[...document.querySelectorAll('yt-page-header-view-model')].filter(visible);
  if(a.length!==1||h.length!==1)return false;
  const handles=a[0].innerText.split('\n').map(x=>x.trim()).filter(x=>/^@[A-Za-z0-9._-]{3,30}$/.test(x));
  const titles=[...h[0].querySelectorAll('h1')].filter(visible).map(x=>x.innerText.trim());
  return handles.length===1&&handles[0]===intent.account&&titles.length===1&&titles[0]===intent.current.title&&/(?:^|[\n•])\s*Private\s*(?:[\n•]|$)/i.test(h[0].innerText||'');
 },{intent:input.intent});
 if(!ok||input.intent.action!=='playlist_rename')throw new Error('precondition_changed');
 let s=String(await page.snapshot({scope:'only_within_viewport'}));let menu=[...s.matchAll(/button "Account menu" \[ref=(\d+)/g)];
 if(menu.length!==1)throw new Error('account_control_ambiguous');await page.click('@'+menu[0][1],{timeout:5000,label:'Close account menu'});
 s=String(await page.snapshot({scope:'only_within_viewport'}));let edit=[...s.matchAll(/button "Edit playlist" \[ref=(\d+)/g)];
 if(edit.length!==1)throw new Error('edit_control_ambiguous');await page.click('@'+edit[0][1],{timeout:5000,label:'Open reviewed playlist editor'});
 await page.waitForSelector('textarea[placeholder="Choose a title"]',{state:'visible',timeout:10000});
 s=String(await page.snapshot({scope:'full_page'}));let titles=[...s.matchAll(/textbox \[ref=(\d+), loc=css:textarea\[placeholder="Choose a title"\]\]/g)];
 if(titles.length!==1)throw new Error('title_control_ambiguous');
 const old=await page.evaluate(()=>[...document.querySelectorAll('textarea[placeholder="Choose a title"]')].filter(e=>e.getBoundingClientRect().width>0).map(e=>e.value));
 if(old.length!==1||old[0]!==input.intent.current.title)throw new Error('playlist_title_changed');
 await page.fill('@'+titles[0][1],input.intent.proposed.title,{timeout:5000});
 snapshot=String(await page.snapshot({scope:'full_page'}));
}catch(error){failure=String(error&&error.message||'playlist_edit_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_edit',receipt_nonce:input.receiptNonce,snapshot,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_playlist_save":
        body = r'''
const input=INPUT;const task=await taskSpace(Number(input.spaceId));const page=task.page('p1');let failure='',snapshot='',dispatched=false;
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 const valid=await page.evaluate(({intent})=>{
  const dialogs=[...document.querySelectorAll('[role="dialog"]')].filter(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return !!(r.width&&r.height&&s.display!=='none'&&s.visibility!=='hidden');});
  if(dialogs.length!==1)return false;
  const inputs=[...dialogs[0].querySelectorAll('textarea[placeholder="Choose a title"]')].filter(e=>e.getBoundingClientRect().width>0);
  return inputs.length===1&&inputs[0].value===intent.proposed.title&&/(?:^|\n)\s*Private\s*(?:\n|$)/i.test(dialogs[0].innerText||'');
 },{intent:input.intent});
 if(!valid)throw new Error('playlist_dialog_changed');
 const s=String(await page.snapshot({scope:'full_page'}));const i=s.lastIndexOf('dialog [ref=');if(i<0)throw new Error('playlist_dialog_missing');
 const lines=s.slice(i).split('\n');const save=lines.map((l,j)=>l.includes('text "Save"')?j:-1).filter(j=>j>=0);
 if(save.length!==1)throw new Error('playlist_save_ambiguous');
 const refs=lines.slice(Math.max(0,save[0]-3),save[0]).filter(l=>/button \[ref=/.test(l)).map(l=>l.match(/\[ref=(\d+)/)?.[1]).filter(Boolean);
 if(refs.length!==1)throw new Error('playlist_save_ambiguous');
 dispatched=true;await page.click('@'+refs[0],{timeout:5000,label:'Save reviewed private playlist title'});
 await page.waitForTimeout(1000);snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
}catch(error){failure=String(error&&error.message||'playlist_save_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_playlist_save',receipt_nonce:input.receiptNonce,snapshot,dispatched,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_native_reload":
        body = r'''
const input=INPUT; const task=await taskSpace(Number(input.spaceId)); const page=task.page('p1');
let failure='',snapshot='',currentUrl='';
try {
 if((await page.url())!==input.expectedUrl)throw new Error('target_changed');
 await page.goto(input.expectedUrl,{timeout:30000,waitUntil:'domcontentloaded'});
 await page.waitForSelector('button[aria-label="Account menu"]',{state:'visible',timeout:10000});
 await page.waitForTimeout(1500);
 currentUrl=await page.url(); if(currentUrl!==input.expectedUrl)throw new Error('target_changed');
 snapshot=String(await page.snapshot({scope:'only_within_viewport'}));
}catch(error){failure=String(error&&error.message||'reload_failed').slice(0,80);}
console.log(JSON.stringify({ok:!failure,phase:'youtube_native_reload',receipt_nonce:input.receiptNonce,current_url:currentUrl,snapshot,failure:failure||null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_channel_filter":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
const page = task.page('p1');
let failure = '', currentUrl = '', snapshot = '';
try {
  const target = new URL(input.expectedUrl), before = new URL(await page.url());
  if (!['youtube.com','www.youtube.com'].includes(target.hostname) || target.pathname !== '/results' ||
      before.origin !== target.origin || before.pathname !== target.pathname || !sameSearch(before, target))
    throw new Error('search_target_changed');
  const count = await page.evaluate(() => [...document.querySelectorAll('button[aria-label="Search filters"]')].filter(e => {
    const r=e.getBoundingClientRect(), s=getComputedStyle(e);
    return r.width>0 && r.height>0 && r.top<innerHeight && r.bottom>0 && s.display!=='none' && s.visibility!=='hidden';
  }).length);
  if (count !== 1) throw new Error('search_filter_unavailable');
  await page.click('button[aria-label="Search filters"]', {timeout:5000, label:'Open search filters'});
  await page.waitForSelector('ytd-search-filter-renderer', {state:'visible', timeout:10000});
  const menu = String(await page.snapshot({scope:'only_within_viewport'}));
  const start = menu.lastIndexOf('dialog [ref=');
  if (start < 0) throw new Error('search_filter_dialog_unavailable');
  const dialog = menu.slice(start);
  const matches = [...dialog.matchAll(/anchor \[ref=(\d+),[^\n]*url=([^\]\s]+)\]\n(?:[ \t]+container "Search for Channels"\n)?[ \t]+text "Channels"/g)];
  if (matches.length !== 1) throw new Error('search_channel_filter_ambiguous');
  const selected = new URL(matches[0][2]);
  if (selected.origin !== target.origin || selected.pathname !== target.pathname ||
      selected.searchParams.getAll('search_query').length !== 1 ||
      selected.searchParams.get('search_query') !== target.searchParams.get('search_query') ||
      selected.searchParams.getAll('sp').length !== 1 || [...selected.searchParams.keys()].some(k => !['search_query','sp'].includes(k)))
    throw new Error('search_filter_target_invalid');
  await page.click('@'+matches[0][1], {timeout:5000, label:'Show channels'});
  await page.waitForURL(selected.href, {timeout:15000});
  await page.waitForSelector('ytd-channel-renderer', {state:'visible', timeout:15000});
  currentUrl = await page.url();
  if (currentUrl !== selected.href) throw new Error('search_filter_target_changed');
  snapshot = await page.snapshot({scope:'only_within_viewport'});
} catch (error) { failure = String(error && error.message || 'search_filter_failed').slice(0,80); }
console.log(JSON.stringify({ok:!failure, phase:'youtube_channel_filter', receipt_nonce:input.receiptNonce,
  current_url:currentUrl, snapshot, failure:failure || null}));
'''.replace("INPUT", encoded)
    elif action == "youtube_transcript_step":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
const page = task.page("p1");
let failure = "", snapshot = "", segments = [], currentUrl = "", clicked = false, alreadyOpen = false, dateEvidence = null, ageEvidence = null;
const readVisibleWatchInfo = () => {
  const visible = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 &&
      r.top < innerHeight && r.left < innerWidth && s.display !== 'none' && s.visibility !== 'hidden' &&
      (typeof el.checkVisibility !== 'function' || el.checkVisibility({opacityProperty: true, visibilityProperty: true})); };
  const watch = [...document.querySelectorAll('ytd-watch-metadata')].filter(visible);
  if (watch.length !== 1) return null;
  const dates = [...watch[0].querySelectorAll('#info-container #info')].filter(visible);
  const relative = [...watch[0].querySelectorAll('#info-container #date-text')].filter(visible)
    .map(el => (el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim())
    .filter(text => /^\d{1,4}\s*(?:seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|wks?|months?|mos?|years?|yrs?)\s+ago$/i.test(text));
  const owners = [...watch[0].querySelectorAll('#owner a[href]')].filter(visible)
    .map(el => el.href).filter(href => { try { const u = new URL(href);
      return u.origin === 'https://www.youtube.com' && /^\/(?:@[A-Za-z0-9._-]{3,30}|channel\/UC[A-Za-z0-9_-]{22})\/?$/.test(u.pathname) && !u.search && !u.hash;
    } catch (_) { return false; } });
  const uniqueOwners = [...new Set(owners.map(href => href.replace(/\/+$/, '')))];
  if (relative.length > 1 || uniqueOwners.length !== 1 || (relative.length === 0 && dates.length !== 1)) return null;
  const text = relative.length === 1 ? relative[0] : (dates[0].innerText || '').replace(/\s+/g, ' ').trim();
  return {date_text: text.slice(0, 80), owner_url: uniqueOwners[0]};
};
try {
  const target = new URL(input.expectedUrl), before = new URL(await page.url());
  if (!['youtube.com', 'www.youtube.com'].includes(target.hostname) || target.pathname !== '/watch' ||
      before.origin !== target.origin || before.pathname !== target.pathname || !sameSearch(before, target)) {
    failure = "transcript_target_changed";
  } else if (input.step === 'expand' || input.step === 'show') {
    const selector = input.step === 'expand'
      ? 'ytd-text-inline-expander #expand'
      : 'ytd-video-description-transcript-section-renderer button';
    const matches = await page.evaluate(({selector, step}) => [...document.querySelectorAll(selector)]
      .filter(el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
        const label = (el.innerText || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
        return r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 &&
          r.top < innerHeight && r.left < innerWidth && s.display !== 'none' && s.visibility !== 'hidden' &&
          (typeof el.checkVisibility !== 'function' || el.checkVisibility({opacityProperty: true, visibilityProperty: true})) &&
          (step === 'expand' ? /^(?:\.\.\.|…)?\s*more$/i.test(label) : /^show transcript$/i.test(label));
      }).map(el => (el.innerText || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim()), {selector, step: input.step});
    alreadyOpen = input.step === 'show' && await page.evaluate(() => {
      const panels = [...document.querySelectorAll('ytd-transcript-renderer, ytd-engagement-panel-section-list-renderer[visibility="ENGAGEMENT_PANEL_VISIBILITY_EXPANDED"]')];
      return panels.some(panel => { const rect = panel.getBoundingClientRect(), style = getComputedStyle(panel);
        return !!(rect.width && rect.height && style.display !== 'none' && style.visibility !== 'hidden' &&
          panel.querySelector('ytd-transcript-segment-renderer, transcript-segment-view-model')); });
    });
    if (alreadyOpen) {
      // Reuse the already-open read-only view without clicking another control.
    } else if (matches.length === 1) {
      // Require the exact validated element and label; do not click ambiguous selectors.
      let clickTarget = selector + ':text-is(' + JSON.stringify(matches[0]) + ')';
      if (input.step === 'expand' && input.captureAge === true)
        ageEvidence = await page.evaluate(readVisibleWatchInfo);
      if (input.step === 'show') {
        const beforeClick = await page.snapshot({scope: 'only_within_viewport'});
        const refs = [...String(beforeClick).matchAll(/button "Show transcript" \[ref=(\d+)/g)];
        if (refs.length !== 1) throw new Error('transcript_control_ambiguous');
        clickTarget = '@' + refs[0][1];
      }
      await page.click(clickTarget,
        {label: input.step === 'expand' ? 'Expand video description' : 'Open video transcript', timeout: 5000});
      clicked = true;
    } else if (matches.length > 1) failure = 'transcript_control_ambiguous';
  } else if (input.step === 'scroll') {
    const viewport = await page.evaluate(() => ({x: Math.floor(innerWidth / 2), y: Math.floor(innerHeight / 2)}));
    await page.mouse.move(viewport.x, viewport.y, {label: 'Focus video page'});
    await page.mouse.wheel(0, 500, {label: 'Find transcript control'});
  } else if (input.step === 'date') {
    dateEvidence = await page.evaluate(readVisibleWatchInfo);
  } else if (input.step === 'extract') {
    await page.waitForSelector('ytd-transcript-segment-renderer, transcript-segment-view-model', {state: 'attached', timeout: 15_000});
    segments = await page.evaluate(() => {
      const panels = [...document.querySelectorAll('ytd-transcript-renderer, ytd-engagement-panel-section-list-renderer[visibility="ENGAGEMENT_PANEL_VISIBILITY_EXPANDED"]')].filter(panel => {
        const style = getComputedStyle(panel), rect = panel.getBoundingClientRect();
        return rect.width && rect.height && style.display !== 'none' && style.visibility !== 'hidden' &&
          panel.querySelector('ytd-transcript-segment-renderer, transcript-segment-view-model');
      });
      if (panels.length !== 1) return [];
      return [...panels[0].querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')].filter(node => {
        const r = node.getBoundingClientRect(), s = getComputedStyle(node);
        return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden' &&
          (typeof node.checkVisibility !== 'function' || node.checkVisibility({opacityProperty: true, visibilityProperty: true}));
      }).slice(0, 2001).map(node => ({
        time: (node.querySelector('.segment-timestamp, .ytwTranscriptSegmentViewModelTimestamp')?.textContent || '').trim(),
        text: (node.querySelector('.segment-text, span.ytAttributedStringHost')?.textContent || '').replace(/\s+/g, ' ').trim()
      }));
    });
  } else failure = 'transcript_step_invalid';
  currentUrl = await page.url();
  const after = new URL(currentUrl);
  if (after.origin !== target.origin || after.pathname !== target.pathname || !sameSearch(after, target))
    failure = 'transcript_target_changed';
  snapshot = await page.snapshot({scope: 'only_within_viewport'});
} catch (error) {
  failure = 'transcript_browser_error:' + String(error && error.name || 'Error').slice(0, 40);
}
console.log(JSON.stringify({ok: !failure, phase: 'youtube_transcript_step', receipt_nonce: input.receiptNonce,
  current_url: currentUrl, snapshot, clicked, already_open: alreadyOpen, segments, date_evidence: dateEvidence, age_evidence: ageEvidence, failure: failure || null}));
'''.replace("INPUT", encoded)
    elif action == "handoff":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
const page = task.page("p1");
const currentUrl = await page.url();
await task.handOff();
console.log(JSON.stringify({ok: true, phase: "handoff", receipt_nonce: input.receiptNonce, current_url: currentUrl}));
'''.replace("INPUT", encoded)
    elif action == "cleanup":
        body = r'''
const input = INPUT;
const task = await taskSpace(Number(input.spaceId));
await task.finish({keep: []});
console.log(JSON.stringify({ok: true, phase: "cleanup", receipt_nonce: input.receiptNonce}));
'''.replace("INPUT", encoded)
    elif action == "prepare_handoff":
        body = r'''
const input = INPUT;
const task = await taskSpace(input.spaceName);
const page = task.page("p1");
let handoffAttempted = false;
try {
  await reuseOrGoto(page, input.url, {timeout: 30_000, waitUntil: "domcontentloaded"});
  await page.waitForLoadState("domcontentloaded", {timeout: 20_000});
  const currentUrl = await page.url();
  const actual = new URL(currentUrl), expected = new URL(input.url);
  const norm = value => value.replace(/\/+$/, "") || "/";
  if (actual.origin !== expected.origin || norm(actual.pathname) !== norm(expected.pathname) || !sameSearch(actual, expected))
    throw new Error("navigation left exact target");
  const title = await page.title();
  const snapshot = await page.snapshot({scope: "only_within_viewport"});
  handoffAttempted = true;
  await task.handOff();
  console.log(JSON.stringify({ok: true, phase: "prepare_handoff", receipt_nonce: input.receiptNonce,
    current_url: currentUrl, title, snapshot: String(snapshot || "").slice(0, 30000)}));
} catch (error) {
  console.log(JSON.stringify({ok: false, phase: "prepare_handoff", receipt_nonce: input.receiptNonce,
    error: String(error && error.name || "Error").slice(0, 60), handoff_attempted: handoffAttempted}));
  if (!handoffAttempted) await task.finish({keep: []});
}
'''.replace("INPUT", encoded)
    else:
        raise ValueError("Unsupported Ego executor phase")
    if action in {"inspect", "verify_read", "prepare_handoff", "youtube_transcript_step", "youtube_channel_filter"}:
        body = body.replace("const input = ", query_helper + "\nconst input = ", 1)
    if action in {"inspect", "prepare_handoff"}:
        marker = 'const task = await taskSpace(input.spaceName);'
        body = body.replace(marker, handoff_guard.replace("PHASE", json.dumps(action)) + "\n" + marker, 1) + "\n}\n"
    return body


class EgoPreflightError(RuntimeError):
    """An allowlisted preflight failure; never expose raw browser diagnostics."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _run_ego(phase: str, data: dict, *, root: Path = APP_ROOT,
             runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run) -> dict:
    run_ego = root / "vendor-skills" / "ego-browser" / "tools" / "run_ego.py"
    preflight = root / "vendor-skills" / "ego-browser" / "tools" / "preflight_ego_browser.py"
    if not run_ego.is_file() or not preflight.is_file():
        raise RuntimeError("Ego Lite shared skill is unavailable")
    ready = runner([sys.executable, str(preflight), "--json"], capture_output=True, text=True, timeout=30, check=False)
    if ready.returncode != 0:
        try:
            state = json.loads(ready.stdout or "{}")
        except (ValueError, TypeError):
            state = {}
        if not isinstance(state, dict):
            state = {}
        status = state.get("status")
        message = state.get("message")
        if status == "not-usable" and isinstance(message, str) and message.startswith("an unmanaged ego-browser copy"):
            code = "ego_router_conflict"
        elif status == "not-connected":
            code = "ego_not_connected"
        else:
            code = "ego_preflight_unavailable"
        raise EgoPreflightError(code)
    nonce = secrets.token_urlsafe(18)
    payload = {**data, "receiptNonce": nonce}
    lease_arg = os.environ.get("PERSONAL_CREW_YOUTUBE_LEASE_FD")
    lease_opts = {}
    if lease_arg is not None:
        if not lease_arg.isdecimal() or int(lease_arg) < 3:
            raise RuntimeError("Invalid inherited YouTube move lease")
        os.fstat(int(lease_arg))  # Fail closed if an expected descriptor was lost.
        lease_opts["pass_fds"] = (int(lease_arg),)
    result = runner([sys.executable, str(run_ego), "--helpers", "--timeout", "120"],
                    input=_script(phase, payload), capture_output=True, text=True, timeout=135, check=False, **lease_opts)
    if result.returncode != 0:
        status = ""
        for line in (result.stderr or "").splitlines():
            if not line.startswith("run_ego: "):
                continue
            try:
                receipt = json.loads(line[len("run_ego: "):])
            except ValueError:
                continue
            if isinstance(receipt, dict):
                status = " (%s, exit %s)" % (
                    str(receipt.get("code", "unknown"))[:40],
                    str(receipt.get("exit", result.returncode))[:8])
                break
        raise RuntimeError("Ego Lite read step failed" + status)
    # ego-browser nodejs currently writes console.log output to stderr. Search
    # both streams for our own structured phase receipt, never return raw logs.
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    for line in reversed(output.splitlines()):
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict) and item.get("phase") == phase and item.get("receipt_nonce") == nonce:
            return item
    raise RuntimeError("Ego Lite returned no verifiable JSON read receipt")


def _local_page_summary(goal: str, title: str, snapshot: str) -> str | None:
    from laya_runtime import app_root
    from networking_summarize import summarize_page

    model_root = app_root()
    return summarize_page(goal, title, snapshot, model_root, model_root)


def _same_page(actual_url: str, target_url: str) -> bool:
    try:
        actual = urllib.parse.urlsplit(public_url(actual_url))
        target = urllib.parse.urlsplit(public_url(target_url))
    except ValueError:
        return False
    normalized = lambda path: path.rstrip("/") or "/"
    if actual.netloc.lower() != target.netloc.lower() or normalized(actual.path) != normalized(target.path):
        return False
    if actual.query == target.query:
        return True
    if actual.hostname not in {"youtube.com", "www.youtube.com"} or actual.path != "/watch" or target.path != "/watch":
        return False
    def canonical(query):
        pairs = urllib.parse.parse_qsl(query, keep_blank_values=True)
        if len({key for key, _value in pairs}) != len(pairs):
            return None
        return sorted((key, value.removesuffix("s") if key == "t" and re.fullmatch(r"\d+s?", value) else value)
                      for key, value in pairs)
    left, right = canonical(actual.query), canonical(target.query)
    return left is not None and right is not None and left == right


def _visible_transcript_segments(rows: Any) -> list[dict]:
    """Validate a bounded visible transcript; never infer missing timestamps."""
    if not isinstance(rows, list) or not rows or len(rows) > 2000:
        raise ValueError("transcript_segments_unavailable")
    clean, size = [], 0
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("time"), str) or not isinstance(row.get("text"), str):
            raise ValueError("transcript_segments_invalid")
        match = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", row["time"].strip())
        if not match:
            raise ValueError("transcript_timestamp_invalid")
        a, b, c = match.groups()
        if int(b) > 59 or (c is not None and int(c) > 59):
            raise ValueError("transcript_timestamp_invalid")
        seconds = int(a) * 60 + int(b) if c is None else int(a) * 3600 + int(b) * 60 + int(c)
        text = " ".join(row["text"].split())
        size += len(text)
        if seconds > 86400 or not text or len(text) > 5000 or size > 100_000:
            raise ValueError("transcript_segments_invalid")
        clean.append({"start_ms": seconds * 1000, "text": text})
    return clean


def _display_url(raw_url: str) -> str:
    """Keep useful query filters while redacting common credential parameters."""
    parsed = urllib.parse.urlsplit(raw_url)
    secret_key = re.compile(r"(token|secret|password|passwd|session|auth|credential|signature|api[_-]?key|access[_-]?key|^key$|^code$)", re.I)
    pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    safe_query = urllib.parse.urlencode([(key, "[redacted]" if secret_key.search(key) else value)
                                        for key, value in pairs])
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, safe_query, ""))


def prepare_handoff(goal: str, raw_url: str, *, space: str | None = None,
                    agent: Any = None, dns_resolver: Callable[..., list] | None = None,
                    root: Path = APP_ROOT) -> dict:
    """Open one exact, validated page in Ego Lite and hand it to the user.

    This function never clicks a site control. Account changes are completed by
    the user in the visible browser after checking the signed-in account and
    exact target on the page.
    """
    url = public_url(raw_url)
    assert_public_dns(url, resolver=dns_resolver)
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 600:
        raise ValueError("Goal is empty or too long")
    if space is None:
        space = "Personal Crew · Laya YouTube · " + secrets.token_hex(8)
    if not isinstance(space, str) or not space.strip() or len(space) > 100:
        raise ValueError("Task space name is empty or too long")
    sys.path.insert(0, str(HERE))
    from laya_driver import route_site_pack, EGO_STOP_RE, INJECTION_RE, normalize_text

    route = route_site_pack(goal, url, agent=agent)
    try:
        receipt = _run_ego("prepare_handoff", {"url": url, "spaceName": space}, root=root)
    except (RuntimeError, OSError, subprocess.SubprocessError):
        # The browser may have accepted the handoff before its receipt was lost.
        return {"ok": False, "handoff_attempted": True, "handed_off": False,
                "verified": False, "error": "ego_handoff_receipt_unavailable", "route": route}
    if not receipt.get("ok"):
        return {"ok": False, "handed_off": False, "verified": False,
                "handoff_attempted": receipt.get("handoff_attempted") is True,
                "error": receipt.get("error", "ego_target_not_verified"), "route": route}
    current = str(receipt.get("current_url") or "")
    if not _same_page(current, url):
        return {"ok": False, "handoff_attempted": True, "handed_off": True, "verified": False,
                "error": "ego_target_mismatch", "route": route}
    title = normalize_text(str(receipt.get("title") or ""))[:300]
    snapshot = normalize_text(str(receipt.get("snapshot") or "")[:MAX_SNAPSHOT])
    safety_wall = bool(EGO_STOP_RE.search(title + "\n" + snapshot)
                       or INJECTION_RE.search(title + "\n" + snapshot))
    return {"ok": True, "handed_off": True, "verified": True,
            "human_review_required": safety_wall, "route": route,
            "url": _display_url(current), "title": title,
            "page_summary": "A sign-in, consent, CAPTCHA, or unusual page state may need your review."
            if safety_wall else "Exact YouTube page opened in Ego Lite; review the signed-in account and target before acting."}


def execute(goal: str, raw_url: str, *, space: str = "Personal Crew · Laya read",
            agent: Any = None, browser: Callable[[str, dict], dict] | None = None,
            summarizer: Callable[[str, str, str], str | None] | None = None,
            advisor: Callable[[str, list[str]], int | None] | None = None,
            advisory_only: bool = False,
            dns_resolver: Callable[..., list] | None = None,
            youtube_transcript: bool = False,
            youtube_video_date: bool = False,
            youtube_channel_filter: bool = False,
            root: Path = APP_ROOT) -> dict:
    url = public_url(raw_url)
    parsed_url = urllib.parse.urlsplit(url)
    video_ids = urllib.parse.parse_qs(parsed_url.query).get("v", [])
    if (youtube_transcript or youtube_video_date) and (parsed_url.hostname not in {"youtube.com", "www.youtube.com"}
            or parsed_url.path != "/watch" or len(video_ids) != 1
            or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_ids[0])):
        raise ValueError("Transcript reading requires one exact YouTube video page")
    if youtube_channel_filter and (parsed_url.hostname not in {"youtube.com", "www.youtube.com"}
            or parsed_url.path != "/results" or len(urllib.parse.parse_qs(parsed_url.query).get("search_query", [])) != 1):
        raise ValueError("Channel filtering requires one exact YouTube search page")
    if browser is None or dns_resolver is not None:
        assert_public_dns(url, resolver=dns_resolver)
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 600:
        raise ValueError("Goal is empty or too long")
    if advisory_only:
        from laya_driver import INJECTION_RE, NEGATIVE_GOAL_RE, WRITE_ACTION_RE, normalize_text
        safe_goal = normalize_text(goal)
        if INJECTION_RE.search(safe_goal) or NEGATIVE_GOAL_RE.search(safe_goal) or WRITE_ACTION_RE.search(safe_goal):
            raise ValueError("Advisory requests must be positive, read-only goals")
    if not isinstance(space, str) or not space.strip() or len(space) > 100:
        raise ValueError("Task space name is empty or too long")
    sys.path.insert(0, str(HERE))
    from laya_driver import route_site_pack

    route = route_site_pack(goal, url, agent=agent)
    call = browser or (lambda phase, data: _run_ego(phase, data, root=root))
    inspected = call("inspect", {"url": url, "spaceName": space})
    space_id = inspected.get("space_id")
    valid_space_id = isinstance(space_id, int) and not isinstance(space_id, bool) and space_id > 0
    if not inspected.get("ok") or not isinstance(inspected.get("snapshot"), str):
        if valid_space_id:
            try:
                call("cleanup", {"spaceId": space_id})
            except Exception:
                pass
        return {"ok": False, "read_only": True, "verified": False,
                "reason": inspected.get("error", "inspection_failed"), "route": route}
    if not valid_space_id:
        return {"ok": False, "read_only": True, "verified": False,
                "reason": "task_space_id_missing", "route": route}
    task_ref = {"spaceId": space_id}
    parsed = urllib.parse.urlsplit(url)
    handoff_attempted = False
    try:
        links = link_candidates(inspected.get("links", []), parsed.netloc)
        decision, choice = choose_read_action(goal, inspected["snapshot"], links, agent=agent)
        if advisory_only and decision.get("kind") != "stop":
            decision = {"kind": "stop", "reason": "A human review was requested."}
        if decision.get("kind") == "stop":
            # Once hand-off is attempted the TaskSpace may belong to the user;
            # never run finish/cleanup on it, even if the receipt is lost.
            handoff_attempted = True
            try:
                handed_off = call("handoff", task_ref)
            except Exception:
                handed_off = {"ok": False}
            suggestion = None
            from laya_driver import INJECTION_RE, NEGATIVE_GOAL_RE, WRITE_ACTION_RE, normalize_text
            safe_goal = normalize_text(goal)
            source = str(choice.get("decision_source", ""))
            eligible = (source.startswith("laya:") and
                        (choice.get("escalate_to_llm") is True or
                         (advisory_only and choice.get("action") != "[stop_and_ask_human]")))
            eligible = eligible or (advisory_only and source in {"rule:exact_target", "rule:read_current_page"})
            if (advisor is not None and handed_off.get("ok") is True and eligible
                    and not (INJECTION_RE.search(safe_goal) or NEGATIVE_GOAL_RE.search(safe_goal)
                             or WRITE_ACTION_RE.search(safe_goal))):
                labels = ["Read the current page"] + [row["label"] for row in links]
                try:
                    index = advisor(safe_goal, labels)
                    if isinstance(index, int) and not isinstance(index, bool) and 1 <= index <= len(labels):
                        suggestion = {"label": labels[index - 1], "unverified": True}
                except Exception:
                    pass  # The user handoff is already complete; advice is optional.
            return {"ok": False, "reason": decision.get("reason"), "route": route,
                    "laya": choice, "current_url": inspected.get("current_url"),
                    "handoff_attempted": True, "handed_off": bool(handed_off.get("ok")),
                    "suggestion": suggestion}
        if youtube_channel_filter:
            if decision.get("kind") != "read_page":
                raise ValueError("channel filter requires current page")
            filtered = call("youtube_channel_filter", {**task_ref, "expectedUrl": inspected.get("current_url")})
            if not isinstance(filtered, dict) or filtered.get("ok") is not True or not isinstance(filtered.get("snapshot"), str):
                call("cleanup", task_ref)
                return {"ok": False, "read_only": True, "verified": False,
                        "reason": "youtube_channel_filter_unavailable", "route": route}
            from laya_driver import EGO_STOP_RE, INJECTION_RE, normalize_text
            filtered_text = normalize_text(filtered["snapshot"][:MAX_SNAPSHOT])
            if EGO_STOP_RE.search(filtered_text) or INJECTION_RE.search(filtered_text):
                handoff_attempted = True
                try:
                    handed_off = call("handoff", task_ref)
                except Exception:
                    handed_off = {"ok": False}
                return {"ok": False, "reason": "search_filter_safety_wall", "route": route,
                        "handoff_attempted": True, "handed_off": bool(handed_off.get("ok"))}
            filtered_url = str(filtered.get("current_url") or "")
            filtered_parts = urllib.parse.urlsplit(filtered_url)
            original_query = urllib.parse.parse_qs(parsed_url.query)
            new_query = urllib.parse.parse_qs(filtered_parts.query)
            if (filtered_parts.scheme != parsed_url.scheme or filtered_parts.netloc != parsed_url.netloc
                    or filtered_parts.path != parsed_url.path or set(new_query) != {"search_query", "sp"}
                    or new_query.get("search_query") != original_query.get("search_query") or len(new_query.get("sp", [])) != 1):
                raise ValueError("channel filter changed search target")
            inspected["current_url"] = filtered_url
        href = decision.get("href")
        expected_origin = "%s://%s" % (parsed.scheme, parsed.netloc)
        verified = call("verify_read", {**task_ref,
            "expectedUrl": inspected.get("current_url"), "expectedOrigin": expected_origin, "href": href})
    except Exception:
        if not handoff_attempted:
            try:
                call("cleanup", task_ref)
            except Exception:
                pass
        raise
    if not verified.get("verified") or not isinstance(verified.get("snapshot"), str):
        try:
            call("cleanup", task_ref)
        except Exception:
            pass
        return {"ok": False, "read_only": True, "verified": False,
                "reason": verified.get("failure", "readback_failed"), "route": route,
                "laya": choice, "action": decision["kind"],
                "url": _display_url(str(verified.get("current_url") or ""))}
    target_url = decision.get("href") or inspected.get("current_url")
    if not isinstance(target_url, str) or not _same_page(str(verified.get("current_url") or ""), target_url):
        try:
            call("cleanup", task_ref)
        except Exception:
            pass
        return {"ok": False, "read_only": True, "verified": False, "reason": "page_changed_after_readback",
                "route": route, "laya": choice, "action": decision["kind"]}

    # YouTube can retain /shorts or /streams in the address bar while silently
    # showing Home when that tab does not exist. URL equality alone is not a
    # successful channel-tab read: never ingest Home's videos as Shorts.
    channel_tab = re.fullmatch(r"/(?:@[A-Za-z0-9._-]{3,30}|channel/UC[A-Za-z0-9_-]{22})/(videos|shorts|streams)/?", parsed.path)
    if parsed.hostname in {"youtube.com", "www.youtube.com"} and channel_tab and decision.get("kind") == "read_page":
        expected_label = {"videos": "videos", "shorts": "shorts", "streams": "live"}[channel_tab.group(1)]
        tabs = verified.get("youtube_selected_tabs")
        if not isinstance(tabs, list) or expected_label not in [str(t).strip().casefold() for t in tabs]:
            call("cleanup", task_ref)
            return {"ok": False, "read_only": True, "verified": False,
                    "reason": "youtube_channel_tab_unavailable", "route": route, "laya": choice,
                    "note": "The requested channel tab was not visibly selected; no upload results were accepted."}

    from laya_driver import EGO_STOP_RE, INJECTION_RE, normalize_text
    verified_text = normalize_text(str(verified.get("title") or "") + "\n" + verified["snapshot"][:MAX_SNAPSHOT])
    if EGO_STOP_RE.search(verified_text) or INJECTION_RE.search(verified_text):
        try:
            handed_off = call("handoff", task_ref)
        except Exception:
            handed_off = {"ok": False}
        return {"ok": False, "read_only": True, "verified": False, "reason": "post_readback_safety_wall",
                "route": route, "laya": choice, "action": decision["kind"],
                "handoff_attempted": True, "handed_off": bool(handed_off.get("ok"))}

    # Library reads aggregate a few individually checked viewports. Each scroll
    # is read-only and has its own exact-page and safety check before another
    # step; the bounded result remains explicitly incomplete downstream.
    if (parsed.hostname in {"youtube.com", "www.youtube.com"}
            and parsed.path.rstrip("/") in {"/feed/playlists", "/feed/channels"}
            and not parsed.query and decision.get("kind") == "read_page"):
        collected = []
        seen = set()
        def add_rows(receipt):
            for row in receipt.get("youtube_rows", []):
                if not isinstance(row, dict):
                    continue
                key = (row.get("kind"), row.get("url"))
                if all(isinstance(part, str) and part for part in key) and key not in seen:
                    seen.add(key)
                    collected.append(row)
        add_rows(verified)
        for _ in range(7):
            try:
                next_read = call("verify_read", {**task_ref, "expectedUrl": target_url,
                    "expectedOrigin": expected_origin, "href": None, "libraryScroll": True})
            except Exception:
                next_read = {}
            if (not isinstance(next_read, dict) or not next_read.get("verified")
                    or not isinstance(next_read.get("snapshot"), str)
                    or not _same_page(str(next_read.get("current_url") or ""), target_url)):
                call("cleanup", task_ref)
                return {"ok": False, "read_only": True, "verified": False,
                        "reason": "library_scroll_unverified", "route": route}
            scan = normalize_text(str(next_read.get("title") or "") + "\n" + next_read["snapshot"][:MAX_SNAPSHOT])
            if EGO_STOP_RE.search(scan) or INJECTION_RE.search(scan):
                try:
                    handed_off = call("handoff", task_ref)
                except Exception:
                    handed_off = {"ok": False}
                return {"ok": False, "read_only": True, "verified": False, "reason": "library_scroll_safety_wall",
                        "route": route, "handoff_attempted": True, "handed_off": bool(handed_off.get("ok"))}
            add_rows(next_read)
        verified["youtube_rows"] = collected[:50]

    if youtube_transcript or youtube_video_date:
        if decision.get("kind") != "read_page":
            call("cleanup", task_ref)
            return {"ok": False, "verified": False, "reason": "transcript_target_not_current"}
        def transcript_step(step):
            try:
                receipt = call("youtube_transcript_step", {**task_ref, "expectedUrl": url, "step": step,
                                                            "captureAge": youtube_video_date})
            except Exception:
                receipt = {"ok": False, "failure": "transcript_step_failed"}
            current = receipt.get("current_url")
            snapshot = receipt.get("snapshot")
            if (not receipt.get("ok") or not isinstance(snapshot, str) or not isinstance(current, str)
                    or not _same_page(current, url)):
                call("cleanup", task_ref)
                return None, {"ok": False, "verified": False,
                              "reason": str(receipt.get("failure") or "transcript_step_unverified")[:100]}
            scan = normalize_text(snapshot[:MAX_SNAPSHOT])
            if EGO_STOP_RE.search(scan) or INJECTION_RE.search(scan):
                try:
                    handed_off = call("handoff", task_ref)
                except Exception:
                    handed_off = {"ok": False}
                return None, {"ok": False, "verified": False, "reason": "transcript_safety_wall",
                              "handoff_attempted": True, "handed_off": bool(handed_off.get("ok"))}
            return receipt, None

        if youtube_video_date:
            age_evidence = None
            for attempt in range(10):
                receipt, error = transcript_step("expand")
                if error:
                    return error
                if receipt.get("clicked") is True:
                    age_evidence = receipt.get("age_evidence")
                    break
                if attempt < 9:
                    _receipt, error = transcript_step("scroll")
                    if error:
                        return error
            else:
                call("cleanup", task_ref)
                return {"ok": False, "verified": False, "reason": "date_control_unavailable"}
            receipt, error = transcript_step("date")
            if error:
                return error
            evidence = receipt.get("date_evidence")
            if (not isinstance(evidence, dict) or set(evidence) != {"date_text", "owner_url"}
                    or not isinstance(evidence["date_text"], str) or not evidence["date_text"]
                    or not isinstance(evidence["owner_url"], str)):
                call("cleanup", task_ref)
                return {"ok": False, "verified": False, "reason": "date_evidence_unavailable"}
            age_text = ""
            if age_evidence is not None:
                if (not isinstance(age_evidence, dict) or set(age_evidence) != {"date_text", "owner_url"}
                        or not isinstance(age_evidence["date_text"], str)
                        or age_evidence["owner_url"] != evidence["owner_url"]):
                    call("cleanup", task_ref)
                    return {"ok": False, "verified": False, "reason": "date_owner_changed"}
                age_text = age_evidence["date_text"]
            cleaned = call("cleanup", task_ref)
            if not isinstance(cleaned, dict) or cleaned.get("ok") is not True:
                return {"ok": False, "verified": False, "reason": "task_cleanup_failed"}
            return {"ok": True, "verified": True, "read_only": True, "route": route,
                    "url": _display_url(url), "video_id": video_ids[0], "age_text": age_text, **evidence}

        expanded = opened = False
        for attempt in range(10):
            if not expanded:
                receipt, error = transcript_step("expand")
                if error:
                    return error
                expanded = receipt.get("clicked") is True
            receipt, error = transcript_step("show")
            if error:
                return error
            if receipt.get("clicked") is True or receipt.get("already_open") is True:
                opened = True
                break
            if attempt < 9:
                _receipt, error = transcript_step("scroll")
                if error:
                    return error
        if not opened:
            call("cleanup", task_ref)
            return {"ok": False, "verified": False, "reason": "transcript_control_unavailable"}
        receipt, error = transcript_step("extract")
        if error:
            return error
        try:
            segments = _visible_transcript_segments(receipt.get("segments"))
        except ValueError as exc:
            call("cleanup", task_ref)
            return {"ok": False, "verified": False, "reason": str(exc)}
        cleaned = call("cleanup", task_ref)
        if not isinstance(cleaned, dict) or cleaned.get("ok") is not True:
            return {"ok": False, "verified": False, "reason": "task_cleanup_failed"}
        return {"ok": True, "verified": True, "read_only": True, "route": route,
                "url": _display_url(url), "video_id": video_ids[0], "segments": segments,
                "language": None, "complete": False,
                "note": "Visible transcript segments only; language and complete coverage are not verified. Review before saving."}

    summarize = summarizer or _local_page_summary
    try:
        summary = summarize(goal, str(verified.get("title") or "")[:1000], verified["snapshot"][:MAX_SNAPSHOT])
    except Exception:
        summary = None
    summary = normalize_text(summary.strip()) if isinstance(summary, str) else ""
    from networking_summarize import _SENSITIVE_OUTPUT_RE
    summary_ok = bool(12 <= len(summary) <= 1200 and not _SENSITIVE_OUTPUT_RE.search(summary)
                      and not INJECTION_RE.search(summary))
    youtube_rows = verified.get("youtube_rows")
    has_youtube_rows = (parsed.hostname in {"youtube.com", "www.youtube.com"}
                        and isinstance(youtube_rows, list) and bool(youtube_rows))
    control = verified.get("youtube_subscription_control")
    channel_page = (parsed.hostname in {"youtube.com", "www.youtube.com"}
                    and decision.get("kind") == "read_page" and _same_page(str(verified.get("current_url") or ""), url)
                    and bool(re.fullmatch(r"/(?:@[A-Za-z0-9._-]{3,30}|channel/UC[A-Za-z0-9_-]{22})/videos/?", parsed.path)))
    control = control if channel_page and isinstance(control, str) and control in {"Subscribe", "Subscribed"} else None
    if not summary_ok and not has_youtube_rows and not control:
        try:
            call("cleanup", task_ref)
        except Exception:
            pass
        return {"ok": False, "read_only": True, "verified": False, "reason": "local_summary_unavailable",
                "route": route, "laya": choice, "action": decision["kind"],
                }
    try:
        cleanup = call("cleanup", task_ref)
        if not isinstance(cleanup, dict) or cleanup.get("ok") is not True:
            raise RuntimeError("Ego Lite cleanup did not confirm success")
    except Exception:
        return {"ok": False, "read_only": True, "verified": False, "reason": "task_cleanup_failed",
                "route": route, "laya": choice, "action": decision["kind"],
                }
    return {"ok": True, "read_only": True, "route": route, "laya": choice,
            "action": decision["kind"], "action_label": decision["label"],
            "url": _display_url(str(verified.get("current_url") or "")),
            "youtube_rows": youtube_rows if has_youtube_rows else [],
            "youtube_subscription_control": control,
            "summary": summary.strip() if summary_ok else "", "summary_local": summary_ok,
            "summary_verified": False, "summary_provenance": "local_model_draft" if summary_ok else "unavailable",
            "verified": True}


def native_probe(goal: str, raw_url: str, kind: str, *, space: str, root: Path = APP_ROOT,
                 browser: Callable[[str, dict], dict] | None = None, guard_space: str | None = None) -> dict:
    """Read an exact YouTube target and its signed-in account, without writes."""
    url = public_url(raw_url)
    parts = urllib.parse.urlsplit(url)
    channel = re.fullmatch(r"/(?:@[A-Za-z0-9._-]{3,30}|channel/UC[A-Za-z0-9_-]{22})/videos/?", parts.path)
    playlist = parts.path == "/playlist" and bool(re.fullmatch(r"list=[A-Za-z0-9_-]{2,64}", parts.query))
    if parts.hostname != "www.youtube.com" or not ((kind == "channel" and channel and not parts.query)
                                                       or (kind in {"playlist", "playlist_items"} and playlist)):
        raise ValueError("Native preview requires one exact YouTube target")
    if browser is None:
        assert_public_dns(url)
    from laya_driver import EGO_STOP_RE, INJECTION_RE, normalize_text
    call = browser or (lambda phase, data: _run_ego(phase, data, root=root))
    if guard_space is not None:
        if not re.fullmatch(r"Personal Crew · YouTube native [a-f0-9]{16}", guard_space):
            raise ValueError("Invalid previous browser operation")
        quiet = call("youtube_native_quiescence", {"operationSpace": guard_space})
        if quiet.get("ok") is not True or quiet.get("count") != 0:
            return {"ok": False, "reason": "prior_browser_space_active"}
    inspected = call("inspect", {"url": url, "spaceName": space})
    ident = inspected.get("space_id")
    if not inspected.get("ok") or not isinstance(ident, int) or isinstance(ident, bool) or ident <= 0:
        return {"ok": False, "reason": "inspection_failed"}
    ref, handed = {"spaceId": ident}, False
    try:
        if not _same_page(str(inspected.get("current_url") or ""), url):
            return {"ok": False, "reason": "target_changed"}
        snapshot = inspected.get("snapshot")
        if not isinstance(snapshot, str):
            return {"ok": False, "reason": "snapshot_unavailable"}
        scan = normalize_text(snapshot[:MAX_SNAPSHOT])
        if EGO_STOP_RE.search(scan) or INJECTION_RE.search(scan):
            handed = True
            receipt = call("handoff", ref)
            return {"ok": False, "reason": "safety_wall", "handoff_attempted": True,
                    "handed_off": receipt.get("ok") is True}
        decision, choice = choose_read_action(goal, snapshot, [], agent=None)
        if decision.get("kind") != "read_page":
            return {"ok": False, "reason": "read_selection_unavailable"}
        probe = call("youtube_native_probe", {**ref, "expectedUrl": url, "kind": kind})
        snapshot = probe.get("snapshot")
        scan = normalize_text(snapshot[:MAX_SNAPSHOT]) if isinstance(snapshot, str) else ""
        if EGO_STOP_RE.search(scan) or INJECTION_RE.search(scan):
            handed = True
            receipt = call("handoff", ref)
            return {"ok": False, "reason": "safety_wall", "handoff_attempted": True,
                    "handed_off": receipt.get("ok") is True}
        if not isinstance(snapshot, str) or not probe.get("ok") or not _same_page(str(probe.get("current_url") or ""), url):
            return {"ok": False, "reason": probe.get("failure") or "native_probe_failed"}
        observation = probe.get("observation")
        if not isinstance(observation, dict) or set(observation) != {"account", "label", "state"}:
            return {"ok": False, "reason": "native_observation_invalid"}
        if guard_space is not None:
            quiet = call("youtube_native_quiescence", {"operationSpace": guard_space})
            if quiet.get("ok") is not True or quiet.get("count") != 0:
                return {"ok": False, "reason": "prior_browser_space_active"}
        return {"ok": True, "verified": True, "url": url, "observation": observation, "laya": choice}
    finally:
        if not handed:
            call("cleanup", ref)


def native_subscribe(intent: dict, raw_url: str, *, space: str, root: Path = APP_ROOT,
                     browser: Callable[[str, dict], dict] | None = None) -> dict:
    """Apply one pre-approved action and verify the result after reload."""
    sys.path.insert(0, str(root))
    from backend.youtube_transactions import _intent
    from laya_driver import EGO_STOP_RE, INJECTION_RE, normalize_text, decide_ego_step
    intent = _intent(intent)
    if intent["action"] not in {"subscribe", "unsubscribe", "playlist_rename", "playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom"}:
        raise ValueError("Action execution is not implemented")
    kind = "playlist_items" if intent["action"] in {"playlist_add", "playlist_remove", "playlist_move_top", "playlist_move_bottom"} else "playlist" if intent["action"] == "playlist_rename" else "channel"
    expected = ("https://www.youtube.com/playlist?list=" + intent["target"] if kind in {"playlist", "playlist_items"} else
                "https://www.youtube.com/" + ("channel/" if intent["target"].startswith("UC") else "") + intent["target"] + "/videos")
    if raw_url != expected or public_url(raw_url) != expected:
        raise ValueError("Reviewed channel and URL do not match")
    if browser is None:
        assert_public_dns(expected)
    call = browser or (lambda phase, data: _run_ego(phase, data, root=root))
    inspected = call("inspect", {"url": expected, "spaceName": space})
    ident = inspected.get("space_id")
    if not inspected.get("ok") or not isinstance(ident, int) or isinstance(ident, bool) or ident <= 0:
        return {"ok": False, "dispatch_attempted": False, "reason": "inspection_failed"}
    ref, handed, attempted = {"spaceId": ident}, False, False
    try:
        def safety(receipt):
            snap = receipt.get("snapshot")
            if not isinstance(snap, str):
                return "missing"
            text = normalize_text(snap[:MAX_SNAPSHOT])
            return "wall" if EGO_STOP_RE.search(text) or INJECTION_RE.search(text) else "ok"
        def handoff():
            nonlocal handed
            handed = True
            receipt = call("handoff", ref)
            return {"ok": False, "dispatch_attempted": attempted, "reason": "safety_wall",
                    "handoff_attempted": True, "handed_off": receipt.get("ok") is True}
        if not _same_page(str(inspected.get("current_url") or ""), expected):
            return {"ok": False, "dispatch_attempted": False, "reason": "target_changed"}
        if safety(inspected) == "wall":
            return handoff()
        if safety(inspected) != "ok":
            return {"ok": False, "dispatch_attempted": False, "reason": "snapshot_unavailable"}
        probe = call("youtube_native_probe", {**ref, "expectedUrl": expected, "kind": kind})
        if safety(probe) == "wall":
            return handoff()
        if (not probe.get("ok") or safety(probe) != "ok" or not _same_page(str(probe.get("current_url") or ""), expected)
                or probe.get("observation") != {"account": intent["account"], "label": intent["target_label"], "state": intent["current"]}):
            return {"ok": False, "dispatch_attempted": False, "reason": "precondition_changed"}
        goal = ("Add the exact reviewed video to the private playlist" if intent["action"] == "playlist_add" else
                "Move the exact reviewed video to the " + ("top" if intent["action"] == "playlist_move_top" else "bottom") + " of the private playlist" if intent["action"] in {"playlist_move_top", "playlist_move_bottom"} else
                "Remove the exact reviewed video from the private playlist" if kind == "playlist_items" else
                "Rename the exact reviewed private playlist" if kind == "playlist" else
                "Subscribe to the exact reviewed channel" if intent["action"] == "subscribe" else "Unsubscribe from the exact reviewed channel")
        selection = decide_ego_step(goal, normalize_text(probe["snapshot"][:MAX_SNAPSHOT]),
                                    [goal, "stop and ask human"], allow_writes=True)
        if selection.get("action") != goal or selection.get("escalate_to_llm"):
            return {"ok": False, "dispatch_attempted": False, "reason": "selection_unavailable"}
        # From this point a lost receipt must be treated as an uncertain write.
        attempted = intent["action"] == "subscribe"
        phase = ("youtube_native_playlist_add_search" if intent["action"] == "playlist_add" else
                 "youtube_native_playlist_remove_menu" if kind == "playlist_items" else
                 "youtube_native_playlist_edit" if kind == "playlist" else "youtube_native_subscribe")
        click = call(phase, {**ref, "expectedUrl": expected, "intent": intent})
        if safety(click) == "wall":
            return handoff()
        if not click.get("ok") or safety(click) != "ok" or (intent["action"] == "subscribe" and click.get("dispatched") is not True):
            return {"ok": False, "dispatch_attempted": bool(click.get("dispatched")), "reason": click.get("failure") or "click_unconfirmed"}
        if kind == "playlist_items":
            if intent["action"] == "playlist_add":
                identity = call("youtube_native_playlist_add_identity", {**ref, "expectedUrl": expected, "intent": intent})
                if safety(identity) == "wall":
                    return handoff()
                if not identity.get("ok") or safety(identity) != "ok":
                    return {"ok": False, "dispatch_attempted": False, "reason": identity.get("failure") or "picker_identity_unverified"}
                selected = call("youtube_native_playlist_add_select", {**ref, "expectedUrl": expected, "intent": intent})
                if safety(selected) == "wall":
                    return handoff()
                if not selected.get("ok") or safety(selected) != "ok":
                    return {"ok": False, "dispatch_attempted": False, "reason": selected.get("failure") or "picker_selection_unverified"}
            attempted = True
            confirm_phase = ("youtube_native_playlist_add_confirm" if intent["action"] == "playlist_add" else
                             "youtube_native_playlist_remove_confirm" if intent["action"] == "playlist_remove" else "youtube_native_playlist_move_confirm")
            removed = call(confirm_phase, {**ref, "expectedUrl": expected, "intent": intent})
            if safety(removed) == "wall":
                return handoff()
            if not removed.get("ok") or removed.get("dispatched") is not True:
                return {"ok": False, "dispatch_attempted": bool(removed.get("dispatched")), "reason": removed.get("failure") or "remove_unverified"}
        if kind == "playlist":
            attempted = True
            saved = call("youtube_native_playlist_save", {**ref, "expectedUrl": expected, "intent": intent})
            if safety(saved) == "wall":
                return handoff()
            if not saved.get("ok") or saved.get("dispatched") is not True:
                return {"ok": False, "dispatch_attempted": bool(saved.get("dispatched")), "reason": saved.get("failure") or "save_unverified"}
        if intent["action"] == "unsubscribe":
            menu = call("youtube_native_unsubscribe_menu", {**ref, "expectedUrl": expected})
            if safety(menu) == "wall":
                return handoff()
            if not menu.get("ok") or safety(menu) != "ok":
                return {"ok": False, "dispatch_attempted": False, "reason": menu.get("failure") or "unsubscribe_menu_unverified"}
            attempted = True
            confirm = call("youtube_native_unsubscribe_confirm", {**ref, "expectedUrl": expected, "intent": intent})
            if safety(confirm) == "wall":
                return handoff()
            if not confirm.get("ok") or confirm.get("dispatched") is not True:
                return {"ok": False, "dispatch_attempted": bool(confirm.get("dispatched")), "reason": confirm.get("failure") or "confirmation_unverified"}
        reloaded = call("youtube_native_reload", {**ref, "expectedUrl": expected})
        if safety(reloaded) == "wall":
            return handoff()
        if not reloaded.get("ok") or safety(reloaded) != "ok":
            return {"ok": False, "dispatch_attempted": True, "reason": "reload_unverified"}
        expected_observation = {"account": intent["account"], "label": intent["proposed"]["title"] if kind in {"playlist", "playlist_items"} else intent["target_label"], "state": intent["proposed"]}
        original_observation = {"account": intent["account"], "label": intent["target_label"], "state": intent["current"]}
        for read_attempt in range(2):
            after = call("youtube_native_probe", {**ref, "expectedUrl": expected, "kind": kind})
            if safety(after) == "wall":
                return handoff()
            observed = after.get("observation")
            if (after.get("ok") and safety(after) == "ok" and _same_page(str(after.get("current_url") or ""), expected)
                    and observed == expected_observation):
                break
            # A fresh, read-only retry can account for a page still hydrating.
            # Never repeat the mutation, and stop on a competing account/state.
            if read_attempt or (after.get("ok") and observed is not None and observed != original_observation):
                return {"ok": False, "dispatch_attempted": True, "reason": "readback_unverified"}
            reloaded = call("youtube_native_reload", {**ref, "expectedUrl": expected})
            if safety(reloaded) == "wall":
                return handoff()
            if not reloaded.get("ok") or safety(reloaded) != "ok":
                return {"ok": False, "dispatch_attempted": True, "reason": "reload_unverified"}
        return {"ok": True, "dispatch_attempted": True,
                "observed": {"account": intent["account"], "target": intent["target"], "state": intent["proposed"]}}
    finally:
        if not handed:
            call("cleanup", ref)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--handoff", action="store_true", help="open the exact page in Ego Lite and hand it to the user")
    ap.add_argument("--youtube-transcript", action="store_true", help="read the selected video's visible transcript")
    ap.add_argument("--youtube-video-date", action="store_true", help="read an exact video's visible date and owner")
    ap.add_argument("--youtube-channel-filter", action="store_true", help="select the visible YouTube Channels search filter")
    ap.add_argument("--advisory-only", action="store_true", help="hand off the page and offer unverified read advice without opening a link")
    ap.add_argument("--youtube-native-probe", choices=("channel", "playlist", "playlist_items"), help="read a signed-in account and exact target for review")
    ap.add_argument("--youtube-native-guard-space", help="refuse a read if this previous browser operation is still active")
    ap.add_argument("--youtube-native-subscribe", action="store_true", help="apply one pre-approved subscription; intent is read from stdin")
    ap.add_argument("--goal", required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--space", default="Personal Crew · Laya read")
    args = ap.parse_args(argv)
    try:
        if args.youtube_video_date and (args.handoff or args.youtube_transcript or args.youtube_channel_filter
                                        or args.youtube_native_probe or args.youtube_native_subscribe):
            raise ValueError("Video date mode cannot be combined with other actions")
        if args.advisory_only and (args.handoff or args.youtube_transcript or args.youtube_video_date or args.youtube_channel_filter
                                   or args.youtube_native_probe or args.youtube_native_subscribe):
            raise ValueError("Advisory-only mode cannot be combined with other actions")
        host = (urllib.parse.urlsplit(args.url).hostname or "").casefold()
        youtube = host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com")
        lock = contextlib.nullcontext()
        if youtube:
            from laya_runtime import app_root
            shared_root = app_root()
            sys.path.insert(0, str(APP_ROOT))
            from backend.core import lock_for
            lock = lock_for(shared_root / "data" / "personal-crew-radar" / "youtube-browser-operation")
        with lock:
            result = (native_subscribe(json.load(sys.stdin), args.url, space=args.space)
                      if args.youtube_native_subscribe else native_probe(args.goal, args.url, args.youtube_native_probe, space=args.space, guard_space=args.youtube_native_guard_space)
                      if args.youtube_native_probe else prepare_handoff(args.goal, args.url, space=args.space)
                      if args.handoff else execute(args.goal, args.url, space=args.space, youtube_transcript=args.youtube_transcript,
                                                   youtube_channel_filter=args.youtube_channel_filter, youtube_video_date=args.youtube_video_date,
                                                   advisory_only=args.advisory_only,
                                                   advisor=__import__('laya_vision').suggest_read_option))
    except EgoPreflightError as exc:
        print(json.dumps({"ok": False, "error": exc.code}, ensure_ascii=False))
        return 78
    except Exception as exc:
        print(json.dumps({"ok": False, "error": type(exc).__name__, "message": str(exc)[:220]}, ensure_ascii=False))
        return 78
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
