"""What the audio actually says: word-timed subtitles and a caption check against the script.

Two questions a learner can ask about a finished narration or podcast, answered from the produced
audio rather than from intent:

* **word-level subtitles** -- the scene-level ``.srt`` a job already writes is coarse; a recogniser's
  per-word times turn it into captions that can follow the voice;
* **caption checking** -- the transcript is compared with the words the script asked for, and the
  difference is reported per scene, so a mis-read word or a missing sentence is visible instead of
  assumed away.

Everything here is offline and path-only until a check is actually asked for: ``status()`` looks at
the runtime interpreter and the model directory, and never starts the interpreter or loads a model.
The comparison and the subtitle grouping are pure functions so they can be tested without a model,
and a check that cannot run says why rather than inventing a result.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from . import config, jobs, runner
from .base import JOB_ID, ContentError, check_course, check_id, make_status, now_iso

WORKER = Path(__file__).resolve().parent / "workers" / "captions_worker.py"
ENGINE = "captions"
CAPTIONS_JSON = "captions.json"
CAPTIONS_SRT = "captions.srt"
#: The audio each backend leaves behind, in the order we would rather read it (the PCM master keeps
#: word times clearest; the compact AAC is what a learner plays).
AUDIO_NAMES = {"narration": ("narration.wav", "narration.m4a"),
               "podcast": ("podcast.wav", "podcast.m4a")}
SETUP_FIX = ("On the Mac, set captions.python, captions.model_dir (and optionally captions.aligner_dir) "
             "in data/content/config.json to the ASR runtime and a local recogniser.")
WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.UNICODE)
#: Spelling differences that sound identical are not mis-read words. Both sides are folded onto one
#: form for the comparison only; the report still prints the words exactly as they were said.
_SPELLING = ((re.compile(r"our$"), "or"), (re.compile(r"ise$"), "ize"), (re.compile(r"isation$"), "ization"),
             (re.compile(r"yse$"), "yze"), (re.compile(r"re$"), "er"))


def _probe():
    """(python, model_dir, aligner_dir) from the settings; empty strings when unset."""
    cfg = config.load()["captions"]
    return cfg["python"], cfg["model_dir"], cfg["aligner_dir"]


def status():
    """What the makers show for this capability: paths only, never a model load."""
    cfg = config.load()["captions"]
    if not WORKER.is_file():
        return make_status(ENGINE, ENGINE, "not-installed",
                           f"The captions worker is missing: {WORKER}", SETUP_FIX, None)
    if not cfg["python"] or not cfg["model_dir"]:
        return make_status(ENGINE, ENGINE, "not-configured",
                           "No speech recogniser is configured (captions.python and captions.model_dir are unset).",
                           SETUP_FIX, None)
    missing = [path for path in (cfg["python"], cfg["model_dir"]) if not Path(path).exists()]
    if cfg["aligner_dir"] and not Path(cfg["aligner_dir"]).exists():
        missing.append(cfg["aligner_dir"])
    if missing:
        return make_status(ENGINE, ENGINE, "not-installed", "Missing: " + ", ".join(missing),
                           SETUP_FIX, Path(cfg["model_dir"]).name)
    return make_status(ENGINE, ENGINE, "ready",
                       f"{Path(cfg['model_dir']).name} will transcribe a finished job on request"
                       + (f", aligned by {Path(cfg['aligner_dir']).name}." if cfg["aligner_dir"] else "."),
                       None, Path(cfg["model_dir"]).name)


def _words(text):
    """The comparable words of a string: lower case, punctuation dropped, spelling folded."""
    found = []
    for raw in WORD.findall((text or "").lower()):
        folded = raw
        for pattern, replacement in _SPELLING:
            folded = pattern.sub(replacement, folded)
        found.append((raw, folded))
    return found


def _diff(expected, heard):
    """Word-level difference between two strings, ignoring spelling that sounds the same."""
    want, got = _words(expected), _words(heard)
    got_folded = [folded for _raw, folded in got]
    used, missing = [False] * len(got_folded), []
    for _raw, folded in want:
        found = next((index for index, value in enumerate(got_folded)
                      if not used[index] and value == folded), None)
        if found is None:
            missing.append(_raw)
        else:
            used[found] = True
    extra = [raw for index, (raw, _folded) in enumerate(got) if not used[index]]
    return {"expected": len(want), "matched": len(want) - len(missing),
            "missing": missing[:40], "extra": extra[:40]}


def compare_script(script, words, cues=None):
    """Per-scene comparison of what was asked for against what was heard.

    *words* is the recogniser's ``[{word, start, end}]``. When *cues* is given (the job's own cue
    list with scene ids and their times) each scene is compared against the words that fall inside
    its window; without it the whole transcript is compared with the whole script, which is weaker
    evidence and is reported as such. Returns ``(rows, summary)``.
    """
    if cues:
        rows = []
        for cue in cues:
            start, end = float(cue.get("start") or 0), float(cue.get("end") or 0)
            heard = [word["word"] for word in words
                     if word.get("start") is not None and start - 0.35 <= float(word["start"]) < end]
            rows.append({"id": cue.get("id"), "said": " ".join(heard),
                         **_diff(cue.get("text") or "", " ".join(heard))})
    else:
        heard = " ".join(word["word"] for word in words)
        rows = [{"id": "whole-audio", "said": heard, **_diff(" ".join(row["text"] for row in script), heard)}]
    expected = sum(len(_words(row["text"])) for row in (cues or script))
    matched = sum(row["matched"] for row in rows)
    summary = {"scenes": len(rows), "words_expected": expected, "words_matched": matched,
               "ratio": round(matched / expected, 4) if expected else None,
               "missing": sum(len(row["missing"]) for row in rows),
               "extra": sum(len(row["extra"]) for row in rows), "by_scene": bool(cues)}
    return rows, summary


def subtitles_from_words(words, *, max_words=7, max_chars=42, gap=0.7):
    """Word-timed SRT text, grouped the way a reader can follow: short lines, breaks at pauses."""
    lines, current = [], []
    for word in words:
        if current:
            too_long = len(current) >= max_words or len(" ".join([entry["word"] for entry in current]
                                                               + [word["word"]])) > max_chars
            paused = float(word["start"]) - float(current[-1]["end"]) >= gap
            if too_long or paused:
                lines.append(current)
                current = []
        current.append(word)
    if current:
        lines.append(current)
    blocks = []
    for index, group in enumerate(lines, 1):
        # The group's end is the latest end it holds, never "the last word's end": if a recogniser
        # ever returned times out of order, an end-before-start caption would be written silently.
        blocks.append(f"{index}\n{_stamp(min(word['start'] for word in group))} --> "
                      f"{_stamp(max(word['end'] for word in group))}\n"
                      f"{' '.join(word['word'] for word in group)}\n")
    return "\n".join(blocks)


def _stamp(seconds):
    seconds = max(0.0, float(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{int(hours):02d}:{int(minutes):02d}:{int(secs):02d},{int(round((secs - int(secs)) * 1000)):03d}"


def _script_rows(course, job):
    """The words the job was asked to say, per cue, from the job's own cue file."""
    folder = config.content_root() / course / job["job_id"]
    for name in ("cues.json", "podcast.json"):
        path = folder / name
        if not path.is_file():
            continue
        data = jobs.read_json(path, limit=8 * 1024 * 1024)
        cues = data.get("cues") if isinstance(data, dict) else None
        if isinstance(cues, list) and cues:
            return ([{"id": str(cue.get("id")), "text": str(cue.get("text") or "")} for cue in cues], cues)
    raise ContentError("This job kept no cue list to check the audio against.")


def check(course_id, job_id, *, run=None):
    """Transcribe one finished job and record what the audio says; returns the record it wrote."""
    check_course(course_id)
    check_id(job_id, JOB_ID, "job id")
    try:
        record = jobs.load(job_id)
    except ContentError:
        # The house convention for "no such job" is KeyError, which the route answers as 404.
        raise KeyError("Unknown content job") from None
    if record.get("course_id") != course_id:
        raise ContentError("That content job belongs to another course")
    if record.get("status") != "completed":
        raise ContentError("Only a finished content job can be checked for captions")
    python, model_dir, aligner_dir = _probe()
    if not python or not model_dir:
        raise ContentError("No speech recogniser is configured. " + SETUP_FIX)
    folder = config.content_root() / course_id / job_id
    audio = next((folder / name for name in AUDIO_NAMES.get(record.get("backend"), ())
                  if (folder / name).is_file()), None)
    if audio is None:
        raise ContentError("This job kept no audio file to transcribe")
    script, cues = _script_rows(course_id, record)
    work = folder / ".captions"
    work.mkdir(parents=True, exist_ok=True)
    script_path, out_path = work / "script.request.json", work / "transcript.json"
    script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if out_path.exists():
        out_path.unlink()
    spec_data = {}
    try:
        spec_data = jobs.read_spec(record)
    except Exception:
        pass
    language = spec_data.get("language") or record.get("language") or "en"
    command = [python, "-B", str(WORKER), "--audio", str(audio), "--script", str(script_path),
               "--out", str(out_path), "--language", language, "--model", model_dir]
    if aligner_dir:
        command += ["--aligner", aligner_dir]
    try:
        result = (run or runner.run_command)(command, timeout=1800)
    except Exception as error:
        raise ContentError(f"The speech recogniser could not run: {error}"[:500]) from None
    if not out_path.is_file():
        detail = (getattr(result, "stderr", "") or "").strip().splitlines()
        raise ContentError("The speech recogniser wrote no transcript. "
                           + (detail[-1][:300] if detail else "No stderr output."))
    heard = jobs.read_json(out_path, limit=16 * 1024 * 1024)
    rows, summary = compare_script(script, heard.get("words") or [], cues=cues)
    srt = subtitles_from_words(heard.get("words") or [])
    report = {"schema_version": 1, "job_id": job_id, "course_id": course_id, "at": now_iso(),
              "recogniser": {"engine": heard.get("engine"), "model_id": heard.get("model_id"),
                             "aligner": heard.get("aligner_dir"), "language": heard.get("language"),
                             "load_seconds": heard.get("load_seconds"),
                             "transcribe_seconds": heard.get("transcribe_seconds")},
              "audio": {"path": audio.name, "sha256": hashlib.sha256(audio.read_bytes()).hexdigest()},
              "transcript": heard.get("text") or "", "words": heard.get("words") or [],
              "scenes": rows, "summary": summary, "srt": CAPTIONS_SRT if srt else None}
    (folder / CAPTIONS_JSON).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if srt:
        (folder / CAPTIONS_SRT).write_text(srt, encoding="utf-8", newline="\n")
    outputs = dict(record.get("outputs") or {})
    outputs["captions"] = f"{course_id}/{job_id}/{CAPTIONS_JSON}"
    if srt:
        outputs["captions_srt"] = f"{course_id}/{job_id}/{CAPTIONS_SRT}"
    record["outputs"] = outputs
    sha_map = dict(record.get("sha256") or {})
    if (folder / CAPTIONS_JSON).is_file():
        sha_map["captions"] = jobs.sha256(folder / CAPTIONS_JSON)
    if srt and (folder / CAPTIONS_SRT).is_file():
        sha_map["captions_srt"] = jobs.sha256(folder / CAPTIONS_SRT)
    record["sha256"] = sha_map
    record["updated_at"] = now_iso()
    jobs.save(record, "captions")
    return {"job_id": job_id, "checked": True, "summary": summary, "recogniser": report["recogniser"],
            "outputs": outputs}
