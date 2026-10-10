#!/usr/bin/env python3
"""One-shot local image worker for a Pruna-optimised Qwen-Image checkpoint.

Run by Learning Hub's image backend with the image runtime interpreter
(``image.python``: a venv holding torch, diffusers and, for the default loader,
pruna). It validates the request before any heavy import, loads the checkpoint
from a local folder only, renders one square PNG and prints a one-line JSON
summary on stdout. Progress goes to stderr.

Nothing is downloaded: HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE are forced on
before any Hugging Face import, and the diffusers loader passes
local_files_only=True. NOT CHECKED (verify on the Mac): the exact Pruna model
id, pruna's support for Apple ``mps``, the diffusers version that ships the
Qwen-Image pipeline, and whether ``PrunaModel.from_pretrained`` on a local
folder stays fully offline.

Usage:
    <runtime>/bin/python -B qwen_image_worker.py --model-dir <dir with model_index.json> \\
        --model-id <configured id> --loader pruna --request <request.json> --out <new image.png>

Exit codes: 0 success; 2 invalid request; 1 runtime or generation failure.
"""
from __future__ import annotations

import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

ENGINE = "qwen-image"
SIZES = (512, 768, 1024, 1328)
LOADERS = ("pruna", "diffusers")
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")


def _text(value, what, high, required=True):
    if value in (None, "") and not required:
        return ""
    if not isinstance(value, str) or not value.strip() or len(value) > high:
        raise ValueError(f"{what} must be 1-{high} characters")
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError(f"{what} cannot contain control characters")
    return value.strip()


def validate(args):
    """Every input checked before torch or diffusers is imported; returns the request."""
    model_dir = Path(args.model_dir)
    if not (model_dir / "model_index.json").is_file():
        raise ValueError(f"model directory has no model_index.json: {model_dir}")
    if not MODEL_ID.fullmatch(args.model_id or ""):
        raise ValueError("model id has unsupported characters")
    if args.loader not in LOADERS:
        raise ValueError(f"loader must be one of {', '.join(LOADERS)}")
    out = Path(args.out)
    if out.suffix.lower() != ".png" or out.exists() or not out.parent.is_dir():
        raise ValueError("--out must be a new .png path in an existing folder")
    data = json.loads(Path(args.request).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) - {"prompt", "negative_prompt", "size", "steps", "seed"}:
        raise ValueError("request must hold only prompt, negative_prompt, size, steps and seed")
    size, steps, seed = data.get("size"), data.get("steps"), data.get("seed")
    if size not in SIZES or type(size) is not int:
        raise ValueError(f"size must be one of {SIZES}")
    if type(steps) is not int or not 1 <= steps <= 200:
        raise ValueError("steps must be 1-200")
    if type(seed) is not int or not 0 <= seed < 2 ** 31:
        raise ValueError("seed must be 0-2147483647")
    return {"prompt": _text(data.get("prompt"), "prompt", 2000),
            "negative_prompt": _text(data.get("negative_prompt"), "negative_prompt", 1000, required=False),
            "size": size, "steps": steps, "seed": seed}


def pick_device(torch):
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        return "mps"
    return "cuda" if torch.cuda.is_available() else "cpu"


def load_pipeline(loader, model_dir, device, torch):
    dtype = torch.bfloat16 if device in ("mps", "cuda") else torch.float32
    if loader == "pruna":
        from pruna import PrunaModel  # NOT CHECKED: offline behaviour on a local folder
        model = PrunaModel.from_pretrained(str(model_dir))
    else:
        from diffusers import DiffusionPipeline
        model = DiffusionPipeline.from_pretrained(str(model_dir), torch_dtype=dtype, local_files_only=True)
    move = getattr(model, "to", None)
    return move(device) if callable(move) else model


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--model-id", required=True, help="the configured id, recorded but not verified")
    parser.add_argument("--loader", default="pruna")
    parser.add_argument("--request", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--validate-only", action="store_true", help="check the request and exit 0")
    args = parser.parse_args(argv)
    try:
        request = validate(args)
    except (ValueError, OSError) as error:
        print(f"qwen-image-worker: invalid request: {error}", file=sys.stderr)
        return 2
    if args.validate_only:
        print(json.dumps({"engine": ENGINE, "validated": True, "model_id": args.model_id}))
        return 0
    try:
        import torch
    except ImportError as error:
        print(f"qwen-image-worker: missing runtime package: {error.name}", file=sys.stderr)
        return 1
    device = pick_device(torch)
    started = time.monotonic()
    try:
        print(f"qwen-image-worker: loading {args.model_id} ({args.loader}) on {device}", file=sys.stderr, flush=True)
        pipeline = load_pipeline(args.loader, args.model_dir, device, torch)
        generator = torch.Generator(device="cpu").manual_seed(request["seed"])
        options = {"prompt": request["prompt"], "width": request["size"], "height": request["size"],
                   "num_inference_steps": request["steps"], "generator": generator}
        if request["negative_prompt"]:
            options["negative_prompt"] = request["negative_prompt"]
        image = pipeline(**options).images[0]
        image.save(args.out, format="PNG")
    except Exception as error:
        print(f"qwen-image-worker: generation failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"engine": ENGINE, "model_id": args.model_id, "model_id_verified": False,
                      "loader": args.loader, "device": device, "width": request["size"],
                      "height": request["size"], "seed": request["seed"],
                      "seconds": round(time.monotonic() - started, 3)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
