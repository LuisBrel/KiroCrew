#!/usr/bin/env python3
"""One-shot image worker for a running local ComfyUI: prompt in, PNG out, nothing else.

Why this exists: Learning Hub's image backend speaks diffusers, and the checkpoints on this machine
are ComfyUI-format single files with their own text encoder and VAE. ComfyUI already runs them, so
this worker hands ComfyUI a workflow it understands and fetches the picture back, instead of asking
for another 30 GB download in a format the machine does not have.

Everything stays on this machine: the endpoint is a local http address, no credential is used, and
the workflow template, the checkpoint names in it and the request are all files on disk.

It lives here, outside the app's ``backend/`` package, on purpose: the Learning Hub backend is
HTTP-free by construction (a test in tests/test_chat_gateway.py enforces it), so every call to the
local renderer sits in this worker and the backend only ever runs it as a subprocess -- the same shape
as every other engine this app drives.

Usage:
    <python> -B learning_media_comfy_worker.py --endpoint http://127.0.0.1:8000 \
        --workflow <template.json> --request <request.json> --out <new image.png> \
        [--timeout 900]
    <python> -B learning_media_comfy_worker.py --endpoint <url> --probe     # is the server up?

``--request`` is ``{"prompt":…, "negative_prompt":…, "size":1024, "seed":…, "steps":8, "prefix":…}``.
Only ``--workflow``'s own placeholders are filled; a template that does not name a value keeps its
own. The last line on stdout is the JSON summary the backend reads.

Exit codes: 0 success; 2 invalid request; 1 ComfyUI answered with a failure.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENGINE = "comfyui"
#: The substitutions a template may carry. A template that omits one simply keeps its own value,
#: so an operator can edit the graph without touching this worker.
FIELDS = {"__PROMPT__": "prompt", "__NEGATIVE__": "negative_prompt", "__SIZE__": "size",
          "__SEED__": "seed", "__STEPS__": "steps", "__PREFIX__": "prefix",
          "__UNET__": "unet", "__LORA__": "lora", "__CLIP__": "clip", "__VAE__": "vae",
          "__SHIFT__": "shift"}
POLL_SECONDS = 1.0


def _local_endpoint(value) -> bool:
    """Exact loopback HTTP base URL; never a prefix match such as localhost.example.net."""
    if not isinstance(value, str) or not value or len(value) > 2048:
        return False
    try:
        parsed = urllib.parse.urlsplit(value)
        parsed.port
    except ValueError:
        return False
    return (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1")
            and parsed.username is None and parsed.password is None
            and parsed.path in ("", "/") and not parsed.query and not parsed.fragment)


def _validate_request(args) -> dict:
    """Validate every input before talking to anything; returns the request."""
    if not _local_endpoint(args.endpoint):
        raise ValueError(f"--endpoint must be a local address, got {args.endpoint!r}")
    template = Path(args.workflow)
    if not template.is_file():
        raise ValueError(f"no workflow template: {template}")
    request_path = Path(args.request)
    if not request_path.is_file():
        raise ValueError(f"no request file: {request_path}")
    out = Path(args.out)
    if out.exists():
        raise ValueError(f"output file already exists: {out}")
    request = json.loads(request_path.read_text(encoding="utf-8"))
    if not isinstance(request, dict) or not str(request.get("prompt") or "").strip():
        raise ValueError("the request needs a non-empty prompt")
    size = request.get("size")
    if size is not None and (type(size) is not int or size < 64 or size > 2048):
        raise ValueError("size must be a whole number of pixels from 64 to 2048")
    steps = request.get("steps")
    if steps is not None and (type(steps) is not int or not 1 <= steps <= 200):
        raise ValueError("steps must be a whole number from 1 to 200")
    if not 30 <= args.timeout <= 3600:
        raise ValueError("timeout must be 30-3600 seconds")
    return request


def _fill(template, request) -> dict:
    """The template's node map with its placeholders replaced (a value the template omits is kept).

    A ComfyUI API workflow is ``{"prompt": {node id: {class_type, inputs}}}``; only the inner node map
    is posted, so only the inner map is returned here.
    """
    nodes = json.loads(json.dumps(template.get("prompt") if "prompt" in template else template))
    if not isinstance(nodes, dict) or not nodes:
        raise ValueError("the workflow template holds no nodes")
    for placeholder, field in FIELDS.items():
        value = request.get(field)
        if value is None:
            continue
        for node in nodes.values():
            for key, current in list((node.get("inputs") or {}).items()):
                if current == placeholder:
                    node["inputs"][key] = value
    left = {value for node in nodes.values() for value in (node.get("inputs") or {}).values()
            if isinstance(value, str) and value.startswith("__") and value.endswith("__")}
    if left:
        raise ValueError("the workflow still carries unfilled placeholders: " + ", ".join(sorted(left)))
    return nodes


def _http_json(url, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8") or "{}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--endpoint", required=True, help="the local ComfyUI base url")
    parser.add_argument("--workflow", help="a ComfyUI API workflow template (JSON)")
    parser.add_argument("--request", help="the values to fill the template with")
    parser.add_argument("--out", help="new PNG file to write")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for the picture")
    parser.add_argument("--probe", action="store_true",
                        help="ask the server what it is and print one JSON line, without rendering")
    args = parser.parse_args(argv)

    if args.probe:
        # Readiness is a question only the server can answer, so the backend asks through this worker
        # rather than calling out itself. No model is loaded and no picture is made.
        if not _local_endpoint(args.endpoint):
            print(f"comfy-worker: --endpoint must be a local address, got {args.endpoint!r}", file=sys.stderr)
            return 2
        try:
            stats = _http_json(f"{args.endpoint.rstrip('/')}/system_stats", timeout=5)
        except Exception as error:  # noqa: BLE001 - any answer other than a JSON reply means not ready
            print(f"comfy-worker: nothing answered at {args.endpoint}: {type(error).__name__}: {error}",
                  file=sys.stderr)
            return 1
        system = stats.get("system") if isinstance(stats, dict) else {}
        devices = stats.get("devices") if isinstance(stats, dict) else []
        print(json.dumps({"engine": ENGINE, "endpoint": args.endpoint,
                          "comfyui_version": (system or {}).get("comfyui_version"),
                          "device": (devices[0].get("name") if devices else None)}))
        return 0
    for needed in ("workflow", "request", "out"):
        if not getattr(args, needed):
            print(f"comfy-worker: invalid request: --{needed} is required unless --probe is used", file=sys.stderr)
            return 2

    try:
        request = _validate_request(args)
        graph = _fill(json.loads(Path(args.workflow).read_text(encoding="utf-8")), request)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"comfy-worker: invalid request: {error}", file=sys.stderr)
        return 2

    base = args.endpoint.rstrip("/")
    started = time.monotonic()
    try:
        queued = _http_json(f"{base}/prompt", {"prompt": graph})
    except urllib.error.HTTPError as error:
        # ComfyUI says which node it could not use; that is the only useful thing to report here.
        reason = error.read().decode("utf-8", "replace")[:600]
        print(f"comfy-worker: ComfyUI refused the workflow ({error.code}): {reason}", file=sys.stderr)
        return 1
    except urllib.error.URLError as error:
        print(f"comfy-worker: no ComfyUI at {base}: {error}", file=sys.stderr)
        return 1
    prompt_id = str(queued.get("prompt_id") or "")
    if not prompt_id:
        print(f"comfy-worker: ComfyUI refused the workflow: {json.dumps(queued)[:400]}", file=sys.stderr)
        return 1
    print(f"comfy-worker: queued {prompt_id}", file=sys.stderr, flush=True)

    deadline = started + args.timeout
    entry = None
    while time.monotonic() < deadline:
        time.sleep(POLL_SECONDS)
        try:
            history = _http_json(f"{base}/history/{prompt_id}")
        except urllib.error.URLError as error:
            print(f"comfy-worker: ComfyUI stopped answering: {error}", file=sys.stderr)
            return 1
        entry = history.get(prompt_id)
        if entry:
            break
    if not entry:
        print(f"comfy-worker: no picture after {args.timeout} seconds", file=sys.stderr)
        return 1

    images = []
    for node in (entry.get("outputs") or {}).values():
        images += list(node.get("images") or [])
    if not images:
        status = (entry.get("status") or {})
        detail = status.get("messages") or status.get("status_str") or "no images in the answer"
        print(f"comfy-worker: ComfyUI produced no image: {str(detail)[:400]}", file=sys.stderr)
        return 1

    image = images[0]
    query = urllib.parse.urlencode({"filename": image.get("filename"), "subfolder": image.get("subfolder") or "",
                                    "type": image.get("type") or "output"})
    try:
        with urllib.request.urlopen(f"{base}/view?{query}", timeout=60) as response:
            body = response.read()
    except urllib.error.URLError as error:
        print(f"comfy-worker: could not fetch the picture: {error}", file=sys.stderr)
        return 1
    if not body.startswith(b"\x89PNG"):
        print("comfy-worker: what ComfyUI returned is not a PNG", file=sys.stderr)
        return 1
    Path(args.out).write_bytes(body)
    seconds = time.monotonic() - started
    print(json.dumps({"engine": ENGINE, "endpoint": base, "prompt_id": prompt_id,
                      "file": image.get("filename"), "bytes": len(body),
                      "size": request.get("size"), "steps": request.get("steps"),
                      "seed": request.get("seed"), "seconds": round(seconds, 3)}))
    print(f"comfy-worker: wrote {args.out} in {seconds:.1f}s", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
