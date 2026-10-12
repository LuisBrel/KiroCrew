"""Two-voice podcast backend: an AI-written script read by two configured voices.

The script is written by the tutor agent and saved with ``save_script`` (kind
``podcast``); this backend never writes words. Each turn is narrated with the
voice configured for its speaker (``podcast.voice_a`` / ``podcast.voice_b``,
or the ``_de`` pair for German), through the narration backend's ``speak()``.
A turn may carry an optional ``pause`` (seconds of silence after it); it travels the
same path as a narration scene's hints, so a script without one is read exactly as
it was before.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import config, lp, registry
from .base import CANDIDATE_LABEL, ContentError, make_status
from .narration import ENGINE_SAPI, SAPI_LIST_VOICES, line_hints, srt, voice_problem

VOICE_FIX = ('Set podcast.voice_a and podcast.voice_b in data/content/config.json to two different '
             'voices (for German also podcast.voice_a_de / voice_b_de). macOS lists them with: say -v "?"')
SAPI_VOICE_FIX = ('Set podcast.voice_a and podcast.voice_b in data/content/config.json to two different '
                  'Windows voices (for German also podcast.voice_a_de / voice_b_de). Windows lists them with: '
                  + SAPI_LIST_VOICES)


def _engine_languages(engine):
    """The languages *engine* narrates on this host, or both when the engine is not one we know.

    An unknown engine (a test double, or one added elsewhere) is treated as able to narrate both,
    so the caller falls back to the plain "pair not set" wording rather than blaming the engine.
    """
    try:
        return tuple(lp.audio().ENGINE_LANGUAGES.get(engine, ("en", "de")))
    except Exception:                      # the engine table is data, never a reason to fail here
        return ("en", "de")


def voices_for(cfg, language):
    """{"A": voice, "B": voice} for *language*, or a ContentError naming what is missing."""
    suffix = "_de" if language == "de" else ""
    pair = {"A": cfg["podcast"][f"voice_a{suffix}"], "B": cfg["podcast"][f"voice_b{suffix}"]}
    engine = cfg["narration"]["engine"]
    for speaker, key in (("A", f"podcast.voice_a{suffix}"), ("B", f"podcast.voice_b{suffix}")):
        problem = voice_problem(engine, pair[speaker])
        if problem:
            raise ContentError(f"{key}: {problem}.")
    if pair["A"] == pair["B"]:
        raise ContentError(f"podcast.voice_a{suffix} and podcast.voice_b{suffix} are the same voice; "
                           "a two-voice podcast needs two.")
    return pair


class Podcast:
    name = "podcast"
    engine = "macos-say"

    def status(self):
        narration = registry.get("narration").status()
        self.engine = narration["engine"]
        if narration["state"] != "ready":
            return make_status(self.name, narration["engine"], narration["state"],
                               "Needs narration: " + narration["detail"], narration["fix"], narration["model_id"])
        cfg = config.load()
        fix = SAPI_VOICE_FIX if narration["engine"] == ENGINE_SAPI else VOICE_FIX
        pairs, problems = {}, {}
        for language in ("en", "de"):
            try:
                pairs[language] = voices_for(cfg, language)
            except ContentError as exc:
                problems[language] = str(exc)
        # One complete pair is enough to be usable: a German course can be a podcast with two
        # German voices and no English pair at all, so readiness must not demand English.
        if not pairs:
            return make_status(self.name, narration["engine"], "not-configured", problems["en"],
                               fix, narration["model_id"])
        if "en" in pairs:
            if "de" in pairs:
                german_note = f"German pair {pairs['de']['A']} / {pairs['de']['B']}"
            elif "de" not in _engine_languages(narration["engine"]):
                # The honest reason: this engine cannot narrate German at all, so no pair could fix
                # it -- which is different from a pair that was simply never set.
                german_note = (f"{narration['engine']} narrates "
                               + " and ".join(_engine_languages(narration["engine"]))
                               + " only, so a German podcast needs an engine that speaks German")
            else:
                german_note = "no German voice pair set"
            detail = f"Two voices: A = {pairs['en']['A']}, B = {pairs['en']['B']}; {german_note}"
        else:
            detail = (f"Two German voices: A = {pairs['de']['A']}, B = {pairs['de']['B']}; "
                      f"{problems['en']}")
        return make_status(self.name, narration["engine"], "ready",
                           detail if detail.endswith(".") else detail + ".", None,
                           narration["model_id"])

    def render(self, spec, out_dir):
        out = Path(out_dir)
        voices, names = spec["voices"], spec["names"]
        # A turn's optional pause rides along on its line (see narration.line_hints).
        lines = [{"id": f"turn-{index:03d}", "text": turn["text"], "voice": voices[turn["speaker"]],
                  "speaker": turn["speaker"], **line_hints(turn)}
                 for index, turn in enumerate(spec["turns"], 1)]
        result = registry.get("narration").speak(
            lines, spec["language"], out, engine=spec["engine"], rate=spec["rate"],
            tail_silence=spec["tail_silence"], stem="turn", joined="podcast")
        cues = result["cues"]
        if len(cues) != len(lines):
            raise ContentError("The narration returned a different number of turns")
        for cue, line in zip(cues, lines):
            cue["speaker"] = line["speaker"]
        (out / "podcast.srt").write_text(srt(cues, label=lambda cue: names[cue["speaker"]]),
                                         encoding="utf-8", newline="\n")
        transcript = [f"# {spec['title']}", ""]
        if spec.get("concept"):
            transcript += [f"Concept: {spec['concept']}", ""]
        transcript += [f"**{names[line['speaker']]}:** {' '.join(line['text'].split())}\n" for line in lines]
        transcript += ["---", "", f"AI-written script read by synthetic voices. {CANDIDATE_LABEL}", ""]
        (out / "transcript.md").write_text("\n".join(transcript), encoding="utf-8", newline="\n")
        manifest = {"schema_version": 1, "kind": "podcast", "title": spec["title"], "language": spec["language"],
                    "engine": spec["engine"], "voices": voices, "names": names, "script_author": "tutor-agent",
                    "review_status": "candidate-requires-listening", **result}
        (out / "podcast.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
        return {"audio": result["audio"], "subtitles": "podcast.srt", "transcript": "transcript.md",
                "cues": "podcast.json"}
