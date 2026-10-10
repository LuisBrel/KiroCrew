#!/usr/bin/env python3
"""Retired scripted video route. Static source validation remains for historical evidence."""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import math
import subprocess
import textwrap
import time
from pathlib import Path
import pymupdf as fitz
from learning_media_audio import synthesize
from learning_media_assets import load_states, state_at, place_svg

ROOT = Path(__file__).resolve().parents[1]
KINDS = {"fraction-bars", "twentieths", "groups", "formula", "worked", "practice", "concept", "asset"}
COLORS = {"paper":"#FCF8F3", "ink":"#221B16", "orange":"#C8613A", "teal":"#287569", "gold":"#EAB55B"}
FONT = fitz.Font("helv")

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def validate(lesson):
    if lesson.get("schema_version") != 1 or not isinstance(lesson.get("scenes"), list) or not 1 <= len(lesson["scenes"]) <= 20:
        raise ValueError("Expected version 1 lesson with 1–20 scenes")
    if not isinstance(lesson.get("title"), str) or not 1 <= len(lesson["title"]) <= 100:
        raise ValueError("A bounded title is required")
    ids = set()
    for scene in lesson["scenes"]:
        sid = scene.get("id")
        if not isinstance(sid, str) or not sid or sid in ids:
            raise ValueError("Scene IDs must be unique")
        ids.add(sid)
        if scene.get("kind") not in KINDS:
            raise ValueError("Unsupported visual kind")
        for field, limit in (("heading", 80), ("narration", 600)):
            if not isinstance(scene.get(field), str) or not 1 <= len(scene[field]) <= limit:
                raise ValueError("Invalid " + field)
        if scene.get("kind") == "asset":
            scene["_visual_states"] = load_states(ROOT, scene)
            if len(scene.get("lines", [])) > 2: raise ValueError("Asset scenes use at most two teaching lines")
        if not isinstance(scene.get("lines"), list) or not 1 <= len(scene["lines"]) <= 5 or any(not isinstance(x, str) or len(x)>150 for x in scene["lines"]):
            raise ValueError("Use 1–5 short teaching lines")
    if any(s["kind"] in {"fraction-bars", "twentieths", "groups"} for s in lesson["scenes"]):
        # This exact reusable visual lesson is qualified only for these values;
        # arbitrary numeric text cannot silently change the diagram's meaning.
        if lesson.get("id") != "fraction-division-cartoon-v1":
            raise ValueError("Fraction visual preset requires its qualified lesson identity")
    visual_states=[v for scene in lesson["scenes"] for v in scene.get("_visual_states",[])]
    if len(visual_states)>100 or sum(len(v["raw"]) for v in visual_states)>12*1024*1024:
        raise ValueError("Lesson exceeds the visual asset budget")
    refs = lesson.get("source_refs")
    if not isinstance(refs, list) or not refs:
        raise ValueError("Source references are required")
    for ref in refs:
        source = (ROOT / ref["path"]).resolve(strict=True)
        source.relative_to(ROOT)
        if sha(source) != ref["sha256"]:
            raise ValueError("Source changed: review the lesson before rendering")
    return lesson

def wrap(value, size, width):
    lines = []; current = ""
    for word in value.split():
        if FONT.text_length(word, fontsize=size) > width:
            raise ValueError("Unbreakable text exceeds the layout")
        candidate = (current + " " + word).strip()
        if current and FONT.text_length(candidate, fontsize=size) > width:
            lines.append(current); current = word
        else: current = candidate
    return lines + ([current] if current else [])

def text(*args, **kwargs):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def rect(*args, **kwargs):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def path(*args, **kwargs):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def presenter(*args, **kwargs):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def frame(*args, **kwargs):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def png(svg):
    with fitz.open(stream=svg.encode(),filetype='svg') as doc:
        return doc[0].get_pixmap(alpha=False).tobytes('png')

def build(lesson_path, output, voice, language, fps=12):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--lesson',required=True);p.add_argument('--output-dir',required=True);p.add_argument('--voice',required=True);p.add_argument('--language',choices=['en','de'],default='en');a=p.parse_args()
    print(json.dumps(build(a.lesson,a.output_dir,a.voice,a.language),indent=2))
