# Models this app uses, and what was removed

Every model below lives on this machine and is used **offline**. Nothing here is downloaded or called
by the app itself: the app reads paths from `data/content/config.json`, and a model that is missing
makes its maker report *not installed* with the exact path rather than falling back to something else.

Licences are recorded so a decision is never accidental. This deployment is **personal use**; the
entries that say *research/non-commercial* are fine here and would not be for anything shipped.

## Tutor response budgets

Learning Hub sends the course context and the selected teaching mode through KiroCrew's
Tutor gateway. KiroCrew owns provider routing and the response budget. When a provider
counts reasoning against the same output limit as the visible reply, reserve room for both
the configured reasoning budget and the complete answer, including any widget block.

For a live check, record the pinned model, reasoning effort, completion status and whether
the browser rendered the whole widget. Use the provider's termination reason when available.
A response cut off mid-block is an incomplete turn. A completed answer that chose prose
instead of a widget is a separate outcome.

## Speech out (the engines the voice popup offers)

| Engine | Where | Size | Licence | Languages |
|---|---|---|---|---|
| macOS `say` | the system | — | Apple | en, de |
| Windows SAPI | the system | — | Microsoft | en, de |
| Kokoro-82M | `~/Models/tts/kokoro-82m` | 339 MB | Apache-2.0 | en |
| Chatterbox v3 | `~/Models/tts/chatterbox-multilingual-v3` | 2.5 GB | MIT | en, de |
| Qwen3-TTS 1.7B CustomVoice | `~/Models/speech/Qwen3-TTS-12Hz-1.7B-CustomVoice` | 4.2 GB | Apache-2.0 | en, de |
| Higgs v2 3B q6 (+ codec) | `~/Models/tts/higgs-audio-v2-3B-mlx-q6`, `…/higgs-audio-v2-tokenizer` | 4.4 GB + 768 MB | Boson Higgs Audio 2 Community (Llama-3.2-derived) | en, de |
| Higgs v2 3B q8 | `~/Models/tts/higgs-audio-v2-3B-mlx-q8` | 5.8 GB | same | en, de |
| VoxCPM2-8bit | `~/Models/speech/VoxCPM2-8bit` | 3.0 GB | Apache-2.0 | en, de |
| Dia 1.6B | `~/Models/tts/dia-1.6b` | 3.0 GB | Apache-2.0 | en (two-host dialogue) |

q6 and q8 are the same model at two precisions: measured on this machine q8 costs +1.4 GB and ~20 %
more time (RTF 0.38 vs 0.32) for no robustness gain, so **q6 is the engine** and q8 is kept for
special pieces.

## Speech in (captions and word timings)

| Purpose | Where | Size | Licence | Languages |
|---|---|---|---|---|
| Recogniser (transcript + word times) | `~/Models/speech/whisper-large-v3-turbo-asr-fp16` | 1.5 GB | MIT | 99+ |
| Forced aligner (script-exact times) | `~/Models/speech/Qwen3-ForcedAligner-0.6B` | 1.7 GB | Apache-2.0 | 11 |
| Runtime for both | `~/Models/runtimes/learning-kokoro-mlx` (mlx-audio 0.5.0) | — | — | — |

Measured: the recogniser transcribes 26 s of narration in ~3.7 s; the aligner adds ~1.6 s and times
the words the *script* meant rather than the words heard. The app runs the recogniser for the
transcript and the comparison, and the aligner for the word times when it is configured.

## Pictures

| Purpose | Where | Size | Licence |
|---|---|---|---|
| DiT | `~/Models/diffusion_models/qwen_image_2.1_int8_convrot.safetensors` | 6.8 GB | Qwen-Image 2.1 weights: **qwen-research** (non-commercial) |
| Speed LoRA (8 steps, no CFG) | `~/Models/loras/…/p_qwen_image_2.1_8step_v0.1.safetensors` | 336 MB | PrunaAI adapter, same base licence |
| Text encoder | `~/Models/text_encoders/qwen3vl_8b_int8_convrot.safetensors` | 8.7 GB | as above |
| VAE | `~/Models/vae/qwen_image_2.1_vae_bf16.safetensors` | 0.3 GB | as above |
| Server that runs them | ComfyUI, `http://127.0.0.1:8000` | — | GPL-3.0 (the server) |

Measured through the app: a 1024 px textbook diagram in **62 s** (warm), 66 s end-to-end. The app
names the checkpoints in `learning-protocol/scripts/learning_media_comfy_workflow.json`, which the
operator can edit. (The worker and the template live under `learning-protocol/scripts/`, not under
`backend/`, because the backend is HTTP-free by construction; see the 0.13.1 entry in `CHANGELOG.md`.)

## Removed on 2026-10-12, and how to get any of it back

Outcome first: the four caption/unused entries below and FLUX.2-klein's two companion files were removed
(≈ 17.8 GB freed; 319 GB free). The survivors were then re-proved on the live app — a caption check ran
end to end (the aligner timed the words) and the image maker answered through ComfyUI.

FLUX.2-klein is now absent **including its companions**: `text_encoders/qwen_3_4b_fp8_mixed.safetensors`
(5.6 GB) and `vae/flux2-vae.safetensors` (168 MB) belonged only to its two workflows, so they went with
it. The removal record is `~/.kiro/kirocrew-apps-install-20261010/removed-models-20261013.json`.

One thing to know: `pipeline-studio` inside this repository still *names* `flux.2-klein-4b` as a **held**
model (its manifest, its catalog and its two workflow templates, with tests that pin that hold). That is
the engine's own plan and it costs nothing on disk, so it was left alone: with the weights gone the
engine reports the model as unavailable rather than runnable. Removing the *name* as well is a small
separate edit to pipeline-studio if it is ever wanted. Note for a restore: the fp8 encoder this stack
used is gated upstream (HTTP 401), so a future attempt should use a non-fp8 encoder or the base repo
below.


The caption stack was reduced to the two models above plus the runtime. Each removal and its reason.
Both lists were re-checked against the disk on 2026-10-12: **every item below was deleted outright and
is not recoverable from this machine** — the records say so plainly because `~/.Trash` was verified
empty, so a restore means re-downloading with the command in the last column. The complete record is
`~/.kiro/kirocrew-apps-install-20261010/removed-models-20261013.json`:

| Removed | Size | Why | Re-download |
|---|---|---|---|
| `~/Models/speech/whisper-large-v3-turbo` | 1.5 GB | weights-only copy: no tokenizer or preprocessor, so it **cannot load offline** at all (`Processor not found`). The `-asr-fp16` copy above is the one mlx-audio documents for this model, and it is the one wired in. | `hf download mlx-community/whisper-large-v3-turbo-asr-fp16 --local-dir ~/Models/speech/whisper-large-v3-turbo-asr-fp16` |
| `~/Models/speech/Qwen3-ASR-0.6B` | 1.8 GB | an ASR that returns text without word timings: measured the same transcript as the recogniser, so it adds nothing to a caption check and cannot produce a word-timed track. | `hf download Qwen/Qwen3-ASR-0.6B --local-dir ~/Models/speech/Qwen3-ASR-0.6B` |
| `~/Models/speech/Qwen3-ASR-1.7B` | 4.4 GB | same as the 0.6B, larger; also the heaviest of the three (5.5 GB peak). | `hf download Qwen/Qwen3-ASR-1.7B --local-dir ~/Models/speech/Qwen3-ASR-1.7B` |
| `~/Models/diffusion_models/FLUX.2-klein-4b-fp8/` | 3.8 GB | could not render here: its fp8 text encoder dies on Apple MPS (`Trying to convert Float8_e4m3fn to the MPS backend`), and its encoder dimension does not match either Qwen3 encoder on disk. Nothing in the app refers to it. | `hf download mlx-community/FLUX.2-klein-4b-fp8 --local-dir ~/Models/diffusion_models/FLUX.2-klein-4b-fp8` |

**Not installed, and not needed:** `Tongyi-MAI/Z-Image-Turbo` (32.9 GB, Apache-2.0) would be the
licence-clean diffusers alternative to Qwen-Image 2.1, and `Qwen/Qwen-Image` (the 20B base, ~40 GB) is
slower than the 2.1 int8 build already here; for personal use the pair on disk is the better stack, so
neither is worth the download. A small recogniser alternative worth knowing about is
`mlx-community/parakeet-tdt-0.6b-v3` (~1.2 GB, CC-BY-4.0, 25 EU languages with word times), which
mlx-audio can already load — only interesting if the whisper copy ever disappoints.
