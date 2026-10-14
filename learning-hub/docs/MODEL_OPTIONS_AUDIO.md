# Speech options: what is installed, and what else is worth knowing

Read-only survey (2026-10-12) of the speech models this app can run, against what is actually on
this Mac. Nothing here was downloaded; sizes marked *unverified* were not published reliably, and
every speed is either measured on this machine or labelled with whose measurement it is. The
installed-and-wired story is in [MODELS.md](MODELS.md); this file is the "what else exists" side.

**Licence column is informational, not a constraint.** This install is personal use only and the
owner has decided licence terms are not a blocker, so no engine is ruled out for licence reasons
alone. Where a row says "skip", the reason is the one stated beside it — usually a missing
Apple-Silicon path or absent word timing, not the licence.

## What is installed and wired

| Role | Artifact | On disk | State |
|---|---|---|---|
| Recogniser (captions) | `mlx-community/whisper-large-v3-turbo-asr-fp16` | 1.5 GB | used by `captions_worker.py` |
| Script aligner (word times) | `Qwen/Qwen3-ForcedAligner-0.6B` | 1.7 GB | used by `captions_worker.py` |
| Dictation (KiroCrew itself) | whisper.cpp `ggml-large-v3-turbo.bin` | 1.5 GB | KiroCrew's own `stt` block, sha-pinned |
| Narration | `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` | 4.2 GB | `qwen3-tts-local` |
| Dialogue podcast | `nari-labs/Dia-1.6B` | 3.0 GB | `dia-mlx-local`, one pass, `[S1]`/`[S2]` |

Two things this survey settled:

- The **2 × 1.5 GB Whisper** are *not* duplicates: one is MLX fp16 for `mlx-audio`, the other is
  whisper.cpp ggml for KiroCrew dictation. Collapsing them would break a consumer, so both stay.
- The **Qwen3-ASR** copies (1.8 GB + 4.4 GB) are **gone** and were not worth keeping: an ASR that
  returns text without word timings adds nothing to a caption check, because the aligner is what
  times the words. Re-download commands are in the removal record.

## ASR candidates (for the caption check)

| Model (repo) | Params | Size | Licence | Word times? | Languages | MLX? | Verdict |
|---|---|---|---|---|---|---|---|
| `whisper-large-v3-turbo-asr-fp16` **(installed)** | 809M | 1.5 GB | MIT | segment (word via heuristics) | 99 | native | baseline; keep |
| `Qwen/Qwen3-ForcedAligner-0.6B` **(installed)** | 0.6B | 1.7 GB | Apache-2.0 | **word**, vs the script | 11 | native | **keep — nothing beats it at "time these exact words"** |
| `mlx-community/parakeet-tdt-0.6b-v3` | 0.6B | ~1.3 GB *unverified* | CC-BY-4.0 | **word + segment, one pass** | 25 EU | native | best candidate to *delete* the aligner dependency for EU languages |
| `Qwen/Qwen3-ASR-0.6B` | 0.6B | ~1.3 GB | Apache-2.0 | segment | 52 | native | language breadth; no word timing |
| `nvidia/canary-1b-v2` | 978M | ~3.9 GB | CC-BY-4.0 | word + segment | 25 EU | community MLX | fallback if Parakeet disappoints |
| `ibm-granite/granite-speech-4.1-2b-plus` | 2B | ~4–5 GB | Apache-2.0 | word via prompt | EN | mlx-audio-swift | one model: ASR + times, EN-centric |
| `nvidia/canary-1b` | 1B | ~4 GB | CC-BY-NC-4.0 | word + segment | 4 | no native MLX | skip: no Metal path (licence fine for personal use) |
| `nyralabs/CrisperWhisper2.0_large` | ~1.5B | ~3 GB | non-commercial (weights *and* outputs) | word | EN, DE | no MLX | optional: verbatim captions are its strength, but no Metal path |
| `CohereLabs/cohere-transcribe-03-2026` | 2B | ~4 GB | Apache-2.0 **gated** | no verified word timing | 14 | community | skip: gated, no timing |
| `distil-whisper/distil-large-v3` | 756M | 1.5 GB | MIT | **unreliable** | EN only | — | skip: EN only, no timing |

**Recommendation: keep the installed pair.** `parakeet-tdt-0.6b-v3` looked like the one candidate
worth a pilot — same size class, native punctuation and casing, times in one pass — so it was
downloaded and measured; the result is below, and it settles the question.

### The Parakeet pilot — run, and did not win

`mlx-community/parakeet-tdt-0.6b-v3` was downloaded (2.3 GB) and run against the same finished job the
current pair had already captioned (`cg-e5b37a606f2f88bf6cef06ea`, "The new default engine reads this
line out loud. And this one, after a short pause."). Measured on this machine:

| | Current pair | Parakeet |
|---|---|---|
| Model size | 3.2 GB (1.5 + 1.7) | 2.3 GB |
| Load | 1.084 s | 0.104 s |
| Transcribe | 1.122 s (whisper) + aligner | 1.842 s |
| Transcript | exact | **exact — same words** |
| Timing unit | **whole words** (`The 0.08→0.16`) | **sub-word pieces** (`ne 0.24→0.32`, `w 0.32→0.48`) |

It is a little faster overall and much faster to load, and the words it heard were identical. What it
does **not** give is the thing the caption check is built on: its aligned tokens are word *pieces*, so
`The new default` arrives as `The` / `ne` / `w` / `de` / `fa` / `ult` and would have to be merged into
words before it could drive subtitles or a per-scene comparison. That is real code for a marginal
speed win, against an aligner that already times the script's own words.

**Verdict: keep the current pair; do not wire Parakeet.** The pilot did its job by settling the
question with numbers instead of a guess. The download is at
`~/Models/speech/parakeet-tdt-0.6b-v3` and can be deleted unless a future run wants it.

## TTS candidates

| Engine (repo) | Size | Licence | One-pass 2-host dialogue? | Verdict |
|---|---|---|---|---|
| `nari-labs/Dia-1.6B` **(installed)** | 3.0 GB | Apache-2.0 | **yes** | **keep — the only one-pass + Apache-2.0 + first-class MLX option** |
| `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` **(installed)** | 4.2 GB | Apache-2.0 | no | **keep for narration** (10 languages, `instruct` control) |
| `OpenMOSS/MOSS-TTSD` | ~2 GB (8-bit MLX) | Apache-2.0 | yes, 1–5 speakers, ~28 min | strongest permissive challenger; pilot before switching |
| `microsoft/VibeVoice-1.5B` | ~5 GB | MIT weights | yes, ≤4 speakers | best long-form, but the official code was withdrawn — community forks only |
| `bosonai/higgs-audio-v3-tts-4b` | ~9 GB | non-commercial | yes | best-sounding dialogue model; usable under the personal-use decision, ~9 GB to download |
| `bosonai/higgs-audio-v2-generation-3B-base` | 11.6 GB bf16 | Higgs Community Licence | yes | installed as MLX q6/q8; licence caveat |
| `hexgrad/Kokoro-82M` | 0.35 GB | Apache-2.0 | no | fastest fallback |
| `ResembleAI/chatterbox` | ~1 GB | MIT | no | top MIT narration option (PerTh watermark on outputs) |
| `coqui/XTTS-v2`, `SWivid/F5-TTS`, `k2-fsa/OmniVoice` | — | non-commercial | no | dated or single-voice; nothing to gain over what is installed |

**Recommendation:** Dia for the two-host podcast, Qwen3-TTS for narration — both already installed
and Apache-2.0. `MOSS-TTSD` is the designated successor to pilot; none of the alternatives is a
drop-in that beats what is wired today.

## Higgs q6 vs q8

Both quantisations are installed (`~/Models/tts/higgs-audio-v2-3B-mlx-q6`, 4.4 GB; `…-q8`, 5.8 GB),
and both ran in the local bake-off (`.build/bakeoff/`, 2026-10-12) at temperature 0.7 and 1.0:

| Run | Clip | Engine |
|---|---|---|
| `higgs-q6-t07.wav` | 7.80 s | q6 |
| `higgs-q6-t10.wav` | 6.64 s | q6 |
| `higgs-q8-t07.wav` | 7.28 s | q8 |
| `higgs-q8-t10.wav` | 7.76 s | q8 |

One measured run at q6: load 1.05 s, generate 2.72 s, real-time factor **0.325**, no truncation, no
limiter applied. **The default is q6** (`higgs-mlx-local`, `MODEL_ID` in the worker); q8 costs 1.4 GB
more for the same engine contract. The choice is a listening call, not a wiring one — both work
through the same worker, and the clips above are the evidence to settle it by ear.

## Which engine actually gets used, measured (2026-10-14)

The survey above asks what *could* run. This section asks what this machine's engines *do* when the
app calls them, because the answer decided a setting. Every engine below was given the **same 65-word
teaching paragraph** and the **same four-turn two-host exchange**, through the app's own
`narration.Narration.speak()` and `podcast.Podcast.render()` on a temporary app data root, with
`HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` and the app's default knobs. Nothing was downloaded and
no cloud model was called. Full method, takes and per-take sha256: the two comparison reports and
their `measurements.json`, kept with this install's walkthrough artefacts at
`~/Desktop/lh-walkthrough/79-voice-engine-comparison.md` and `80-dia-comparison.md` (scratch takes
themselves are not kept).

### One voice — the same paragraph

| Engine | Voice | Seconds | Words/s | Mean dBFS | F0 median | F0 range |
|---|---|---|---|---|---|---|
| `macos-say` | Samantha | 21.17 | 3.07 | **−16.0** | 174.6 | 5.21 st |
| `qwen3-tts-local` | Serena | 28.52 | 2.28 | −26.5 | 239.9 | 9.00 st |
| `qwen3-tts-local` | Ryan | 34.28 | **1.90** | −22.5 | 150.3 | 9.60 st |
| `kokoro-mlx-local` | af_heart | 23.55 | 2.76 | −26.3 | 196.0 | 7.40 st |
| `chatterbox-mlx-local` | house-female | 22.86 | 2.84 | −25.2 | 201.7 | **9.80 st** |
| `higgs-mlx-local` | house-female | 25.16 | 2.58 | −27.6 | 185.0 | 7.95 st |
| `voxcpm2-mlx-local` | house-female | 20.76 | **3.13** | −20.8 | 210.1 | 6.90 st |

### Two hosts — the same four turns

| Engine | A / B | Seconds | Mean dBFS | A median | B median | **Host gap** |
|---|---|---|---|---|---|---|
| `macos-say` | Samantha / Daniel | 15.05 | −18.0 | 183.4 | 120.0 | **−7.35 st** |
| `qwen3-tts-local` | Serena / Ryan | 17.44 | −23.8 | 228.5 | 178.9 | **−4.24 st** |
| `kokoro-mlx-local` | af_heart / af_bella | 17.57 | −27.3 | 197.7 | 203.5 | +0.50 st |
| `dia-mlx-local` | S1 / S2 (one pass) | 9.64 | **−16.3** | 136–228 Hz | 171–253 Hz | +2.60 st, ranges overlap |

Three engines could not voice a second host at all on this machine, and said so rather than
substituting: Chatterbox, Higgs and VoxCPM2 have exactly **one reference clip per language**, so a
second voice is `No en reference clip called 'house-male'`. Kokoro's second voice is not in the local
Hugging Face snapshot (`voices/am_michael.safetensors` is missing), and its two available female
voices are 0.5 semitones apart — one voice by pitch.

### What the numbers decided

**The saved engine, `qwen3-tts-local`, stays.** It is the only engine that is both (a) able to voice
**two distinct hosts** — a 4.24-semitone gap, with the two hosts' pitch ranges not overlapping — and
(b) able to read a **style direction** at all, so the stored "speak like a patient teacher" sentence
does something. It is also the only engine offering a real male/female choice (150 Hz vs 240 Hz) in
both English and German.

Two candidates were measured and did **not** win:

- **Kokoro** is faster and its pace knob is real, but its two voices are one voice by pitch and it is
  English-only. The owner excluded it by name.
- **Dia** (`dia-mlx-local`) is the one-pass two-host model and fits the podcast path — but on the same
  exchange it produced **2.60 semitones** between hosts *with fully overlapping pitch ranges*, spoke
  the dialogue as one unbroken stream with **no pause ≥ 0.3 s** where Qwen made five, ran ~7 dB hot
  and tripped its own limiter, and publishes **no per-turn boundaries**, so the app's per-turn cues
  (and the captions that read them) have nothing to read. It also cannot narrate one voice at all.

Two limits on all of the above, stated so they are not mistaken for more than they are:

- **Pitch movement is a proxy for expressiveness, not a quality verdict.** Nobody listened to these
  takes programmatically; whether an engine *sounds* good is a listening call. The /tmp comparison
  takes were scratch and are not kept, so the same single line was re-rendered afterwards **through
  the app's own preview route** and kept for the ear at
  `~/Desktop/lh-walkthrough/81-preview-<engine>.m4a` (five model engines; `macos-say` is not offered by
  that route, and Dia's preview is refused with the reason it has no single voice).
- **The engine choice is machine-wide.** There is no separate `podcast.engine`, so selecting Dia for
  podcasts also selects it for single-voice narration, which Dia refuses by design. A per-kind engine
  setting would be the change if Dia ever wins on a listening test.
