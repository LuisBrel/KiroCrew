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
import re
import shutil
from pathlib import Path

from . import config, lp, registry, runner
from .base import CANDIDATE_LABEL, ContentError, make_status
from .narration import (ENGINE_DIA, ENGINE_SAPI, FFMPEG_FIX, SAMPLE_RATE, SAPI_LIST_VOICES,
                        engine_probe, ffmpeg_fix, line_hints, srt, voice_problem)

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
        # Dia is checked FIRST, before the "needs narration" shortcut: the narration backend reports
        # this engine as not-configured (a single voice is not its shape), and asking it for readiness
        # would make the one backend Dia exists for look broken.
        if narration["engine"] == ENGINE_DIA:
            # Dia is the dialogue engine: this backend is exactly what it is for, and it takes its two
            # speakers from the script's tags rather than from a voice pair -- so readiness is its own
            # probe (paths only) and never a voice check.
            state, detail, fix, model_id = engine_probe(ENGINE_DIA)
            if state != "ready":
                return make_status(self.name, ENGINE_DIA, state, detail, fix, model_id)
            if not config.find_tool(config.load(), "ffmpeg"):
                return make_status(self.name, ENGINE_DIA, "not-configured",
                                   f"ffmpeg is required for a podcast ({ffmpeg_fix()}).",
                                   ffmpeg_fix(), model_id)
            return make_status(self.name, ENGINE_DIA, "ready",
                               "Dia renders both hosts in one pass from the script's [S1] and [S2] "
                               "tags; no voice pair is needed. English only.", None, model_id)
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

    def _render_dialogue(self, spec, out):
        """One pass for the whole exchange, the way Dia is built.

        Every turn is prefixed with its own ``[S1]``/``[S2]`` tag and the model renders the dialogue
        as one performance, which is the point of this engine: the turns overlap in the writing rather
        than being cut together afterwards. The price is honest and written into the manifest: one
        generation means one audio stream, so *turn* times are not measured here -- run the caption
        check (which aligns the words) when word or turn timings are wanted.

        Returns the same outputs a turn-taking podcast does, so nothing downstream needs to know.
        """
        out.mkdir(parents=True, exist_ok=True)     # the worker writes into it, like speak()'s callers
        audio = lp.audio()
        language = spec["language"]
        if language not in audio.DIA_LANGUAGES:
            raise ContentError("Dia is English only; it cannot narrate " + repr(language))
        def _clean_dia(text):
            # Replace unescaped brackets so Dia's speaker parser doesn't crash on text like a[0] or [1]
            return re.sub(r"\[(?!(?:S1|S2)\])", "(", text).replace("]", ")")
        cleaned_turns = [
            f"[{'S1' if turn['speaker'] == 'A' else 'S2'}] {' '.join(_clean_dia(turn['text']).split())}"
            for turn in spec["turns"]
        ]
        tagged = " ".join(cleaned_turns)
        # What the learner reads never shows a tag: the tags are the model's direction, not words
        # (verified by re-transcribing a Dia take, which returns the sentences and no tags at all).
        spoken = " ".join(" ".join(turn["text"].split()) for turn in spec["turns"])
        scenes = [{"id": "dialogue", "narration": tagged}]
        python, model = audio.dia_python(), audio.dia_model()
        dia_worker = lp.worker(ENGINE_DIA)
        missing = [path for path in (python, model, str(dia_worker)) if not Path(path).exists()]
        if missing:
            raise ContentError(
                "Dia narration engine unavailable -- missing: " + ", ".join(missing)
                + ". Set LEARNING_DIA_PYTHON / LEARNING_DIA_MODEL."
            )
        work = out / "engine"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True, exist_ok=True)
        scenes_path = out / "scenes.request.json"
        scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cfg = config.load()
        timeout = int(cfg.get("jobs", {}).get("timeout", 1800))
        command = [python, dia_worker, "--model", model, "--scenes", str(scenes_path),
                   "--out-dir", str(work), "--language", language]
        result = runner.run_command(command, timeout=timeout)
        summary = runner.last_json(result.stdout, ENGINE_DIA)
        source = out / "engine" / "scene-001.wav"
        if not source.is_file():
            raise ContentError("The Dia worker wrote no audio for this dialogue")
        ffmpeg = config.find_tool(config.load(), "ffmpeg")
        if not ffmpeg:
            raise ContentError(f"ffmpeg is required for a podcast ({ffmpeg_fix()})")
        # `-y`, never `-n`: ffmpeg refuses to overwrite an existing file with `-n` and still exits 0,
        # so a stale podcast.wav left by an earlier attempt would be measured and served as this
        # dialogue's master. Each target is removed first, so ffmpeg always writes fresh bytes.
        podcast_wav = out / "podcast.wav"
        podcast_wav.unlink(missing_ok=True)
        runner.run_command([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(source),
                            "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(podcast_wav)],
                           timeout=600)
        measured = audio.inspect_wav(podcast_wav)
        podcast_m4a = out / "podcast.m4a"
        podcast_m4a.unlink(missing_ok=True)
        runner.run_command([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(podcast_wav),
                            "-c:a", "aac", "-b:a", "96k", str(podcast_m4a)], timeout=600)
        names = spec["names"]
        words = sum(len(turn["text"].split()) for turn in spec["turns"])
        manifest = {"schema_version": 1, "kind": "podcast", "title": spec["title"], "language": language,
                    "engine": spec["engine"], "voices": None, "names": names, "script_author": "tutor-agent",
                    "one_pass_dialogue": True,
                    "turn_times": "not measured: one generation renders the whole exchange; run the "
                                  "caption check for word times",
                    # The one-pass route hands the whole exchange over as text, so a turn's own
                    # `delivery` and `pause` never reach it. The narrator's ordinary path applies both
                    # (narration.line_hints), so a script written for that path renders differently
                    # here -- and the manifest says so rather than letting a listener wonder.
                    "turn_delivery": "not applied: Dia renders the whole exchange in one pass; turn "
                                     "presets and pauses are honoured on the turn-taking engines",
                    "review_status": "candidate-requires-listening",
                    "audio": podcast_m4a.name, "master": podcast_wav.name,
                    "duration": measured["duration"], "words": words,
                    "cues": [{"id": "dialogue", "text": spoken, "voice": None, "speaker": None,
                              "start": 0.0, "speech_end": measured["duration"], "end": measured["duration"],
                              "audio_path": podcast_wav.name, "sha256": measured["sha256"],
                              "rms_dbfs": measured["rms_dbfs"], "peak": measured["peak"]}]}
        (out / "podcast.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
        (out / "podcast.srt").write_text(
            srt([{"start": 0.0, "speech_end": measured["duration"], "end": measured["duration"],
                  "text": spoken, "speaker": None}]), encoding="utf-8", newline="\n")
        transcript = [f"# {spec['title']}", ""]
        if spec.get("concept"):
            transcript += [f"Concept: {spec['concept']}", ""]
        transcript += [f"**{names[turn['speaker']]}:** {' '.join(turn['text'].split())}\n"
                       for turn in spec["turns"]]
        # Only the spoken words and the artifact's own caveat go in the transcript a learner reads.
        # How the audio was rendered (one pass, no per-turn times) is this file's business and is
        # already recorded honestly in podcast.json -- a reader does not need the engine's diary.
        transcript += ["---", "", CANDIDATE_LABEL, ""]
        (out / "transcript.md").write_text("\n".join(transcript), encoding="utf-8", newline="\n")
        return {"audio": podcast_m4a.name, "subtitles": "podcast.srt", "transcript": "transcript.md",
                "cues": "podcast.json"}

    def render(self, spec, out_dir):
        out = Path(out_dir)
        if spec["engine"] == ENGINE_DIA:
            return self._render_dialogue(spec, out)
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
                    "review_status": "candidate-requires-listening",
                    # Every other manifest calls this `duration`; a turn-taking podcast carried only the
                    # measured `total_duration` the narration backend reports. Same number, two names, so a
                    # reader had to know which backend made the file to find it. Both are kept: nothing
                    # that reads the old key breaks, and `duration` is the same measured value.
                    "duration": round(float(result.get("total_duration") or 0), 3),
                    # ...and the word count the one-pass dialogue manifest already states, so the two
                    # shapes of the same kind describe themselves the same way.
                    "words": sum(len(line["text"].split()) for line in lines), **result}
        (out / "podcast.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
        return {"audio": result["audio"], "subtitles": "podcast.srt", "transcript": "transcript.md",
                "cues": "podcast.json"}
