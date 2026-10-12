# Image options: what is installed, and what else exists

Read-only survey (2026-10-12). Speeds are labelled with who measured them; *unverified* means no
reliable published number. The installed-and-wired story is in [MODELS.md](MODELS.md).

## What is installed and wired (measured through the app)

| Piece | File | Size |
|---|---|---|
| Base model | `qwen_image_2.1_int8_convrot.safetensors` (Qwen-Image **2.1**, 7B DiT) | 6.8 GB |
| Speed LoRA | `p_qwen_image_2.1_8step_v0.1.safetensors` (PrunaAI, 8 steps) | 320 MB |
| Text encoder | `qwen3vl_8b_int8_convrot.safetensors` | 8.7 GB |
| VAE | `qwen_image_2.1_vae_bf16.safetensors` | 644 MB |
| Server | ComfyUI 0.37.0, `http://127.0.0.1:8000` | — |

Measured here: **1024 px in ~62 s**, **1328 px in ~160 s**.

**Licence note (informational — not a constraint here).** Qwen-Image **2.1** ships under the **Qwen
Research licence, non-commercial** (commercial use by request), and that covers the base weights *and*
every 2.1 distillation LoRA below, including Pruna. **This install is personal use only, so the
owner has decided that is not a blocker** and nothing needs swapping for licence reasons. Qwen-Image
**2512** (the 20B line) and **Z-Image** are Apache-2.0 and would be the path *if* this ever ships
commercially — that is the only situation in which the line above would matter.

## Family comparison (Apple Silicon, 1024 px)

| Family (repo) | Params | Apple-Silicon runnable? | Speed | Text/labels | Licence |
|---|---|---|---|---|---|
| **Qwen-Image 2.1** (installed) | 7B DiT + Qwen3-VL-8B | yes; int8 dequantises on MPS (ComfyUI ≥0.37.2 disables int8 *compute* on MPS, so no int8 kernel win) | **62 s (ours)**; 52 s @6 steps / 70 s Pruna @8 steps (TensorSharp2 author, M5 Pro, Q4_K_M) | **strongest of this group**; native 2K + RGBA | Qwen Research — non-commercial |
| Qwen-Image **2512** | 20B MMDiT | yes but heavy (≥24 GB at Q8); no MPS number | *unverified* | **best open text**: UltraText 68.0 vs Z-Image 54.4 | **Apache-2.0** |
| Z-Image-Turbo | 6B S3-DiT | yes, widely run on Mac | 60–80 s (M3 Max), 69.7 s (Core AI port author, M4 Max), 160 s (Medium), 3–4 min (Reddit, M4 16 GB) | short labels OK, **dense/long text weak** (UltraText 54.4) | **Apache-2.0** |
| FLUX.1 schnell / dev | 12B | yes (bf16/GGUF; **fp8 fails on MPS**) | *unverified* | middling, long strings garble | schnell Apache-2.0; dev non-commercial |
| FLUX.2 klein 4B / 9B | 4B / 9B | 4B yes via int8/bf16 | *unverified* | good short text | klein-4B Apache-2.0 |
| SDXL / SD3.5 | 3.5B / 8B | yes, mature | SDXL ~20–40 s | SDXL poor; SD3.5 moderate | OpenRAIL++ / Stability Community (gated) |
| Lumina-Image 2.0 | 2.6B | yes | fast | modest | **Apache-2.0** |
| HiDream-O1-Image (2026) | 8B | *unverified* — fp8 Gemma-4 encoder is the same MPS risk that removed FLUX.2-klein | *unverified* | vendor claims best open | **MIT** |

## Speed LoRAs for Qwen-Image 2.1

| Repo | Steps | Licence | Notes |
|---|---|---|---|
| `PrunaAI/Pruna-Qwen-Image-2.1` **8-step (installed)** | 8 (also 5) | qwen-research | must stay **unmerged** into quantised weights; Pruna publishes no quality number |
| `Qwen/Qwen-Image-2.1-Turbo` | 8 | qwen-research | **official 8-step checkpoint** (not a LoRA); trained sigma schedule built in — replaces LoRA stacking |
| `Viggle/Qwen-Image-2.1-viggle-turbo` | 5–6 | qwen-research | ships int8 **and** GGUF ComfyUI workflows; best speed/quality in one community test |
| `alibaba-pai/Qwen-Image-2.1-Fun-Acc-LoRAs` | 4 | qwen-research | trained at 2K; card admits weak small dense text |
| `ThakiCloud/Qwen-Image-2.1-FewStep-v0.1` | 5 / 8 | qwen-research | claims +0.46 PickScore over Pruna 8-step (its own test) |

## Recommendation

**Keep what is installed for now; the one upgrade worth piloting is the official
`Qwen-Image-2.1-Turbo` int8 checkpoint**, which replaces base + LoRA with a trained 8-step schedule
and the same ~60 s. Do not expect a step change from anything else: Z-Image is *not* faster on MPS and
is worse at dense labels, and the heavier families do not run well here.

For **label-dense teaching diagrams**, few-step distillation is exactly where small text degrades —
both Pruna's and Fun-Acc's cards say quality still trails the 40-step teacher. Keep a 40-step base path
for the diagrams that matter, and settle any swap by running the same three prompts through both paths
on this machine (the newer/turbo numbers above are *unverified* here).
