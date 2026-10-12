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
