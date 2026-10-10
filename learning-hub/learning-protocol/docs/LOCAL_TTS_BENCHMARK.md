# Dedicated local TTS evaluation — bounded candidate

A Qwen3-TTS 0.6B CustomVoice MLX benchmark completed locally using preset **Ryan**, with English and German sentences. No cloning, cloud provider, credential or automatic baseline switch was used. The existing macOS `say` adapter remains unchanged.

## Exact candidate

- Model: `mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit`.
- Revision: `08c72cad5e2fd0f41730c8bd1f28149585e46361`.
- Runtime: isolated `mlx-audio==0.5.3`; complete dependencies retained in `requirements.lock.txt`.
- Model and speech tokenizer: **1,693,604,738 bytes**, below the 3 GiB admission cap.
- Complete benchmark directory: **2,075,856 KiB (~1.98 GiB)**, below the 5 GiB cap. Free disk remained ~160 GiB, above the 60 GiB reserve.
- Setup/download: **53.83 seconds**, with file-size and available LFS SHA-256 verification.

The official Qwen model supports preset-voice synthesis; the MLX community provides the converted weights, and MLX Audio documents `generate_custom_voice`. These are separate upstream components: [Qwen model](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice), [pinned MLX conversion](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit/tree/08c72cad5e2fd0f41730c8bd1f28149585e46361), [MLX Audio Python API](https://github.com/Blaizzy/mlx-audio/blob/main/docs/getting-started/quickstart-python.md).

## Measured execution

The initial process took **28.64 seconds** for imports, loading and four generations; first audio arrived after **24.33 seconds**. Imports took 2.34 seconds and model loading 16.99 seconds. However, two outputs reached the initial 220-token/17.6-second cap. Those outputs remain flagged as suspected nontermination/truncation and are not accepted examples.

One bounded retry used documented default temperature 0.9, seed 42 reset per sentence and max_tokens 320. This was a fresh process with already cached runtime/model files; it is not a fully cold system start.

| Retry | Generation wall time | Audio duration | Token count |
|---|---:|---:|---:|
| English first | 1.069 s | 6.56 s | 82 |
| English warm | 0.976 s | 6.56 s | 82 |
| German first | 0.616 s | 4.16 s | 52 |
| German warm | 0.621 s | 4.16 s | 52 |

Retry imports took **0.624 seconds**, loading **2.874 seconds**, and first audio arrived after **4.571 seconds**. Full retry wall time was **6.789 seconds** (6.909 seconds including supervision). Matching first/warm hashes show deterministic repeat generation for these fixed inputs; none reached the token cap.

Peak MLX memory was **6.38 GiB initially**, **5.09 GiB on retry**. Sampled process RSS was ~1.82 GiB; these are different measurements and must not be added. A 12 GiB MLX allocation limit plus an owned-process RSS watchdog and 300-second timeout were active. The prior video processes were absent and their GPU lock was held during each run. Both owned inference jobs exited successfully; the lock was released.

## Review boundary

Audio files are nonempty, nonclipped PCM WAVs with measured signal levels and hashes. They remain **candidates requiring listening**: intelligibility, pronunciation, German accent, mathematical wording and general stability have not been independently accepted. A Transformers model-type compatibility warning was emitted and retained in the logs. Two short sentences do not establish dependable long-form tutoring narration.

No new provider default or fallback was configured. The candidate is available for explicit review, not automatically connected to all courses.

## Retained evidence

Delivered review evidence is available in [local-tts-2026-09-14](../output/media-benchmarks/local-tts-2026-09-14/), including [benchmark summary](../output/media-benchmarks/local-tts-2026-09-14/benchmark-summary.json), [English candidate](../output/media-benchmarks/local-tts-2026-09-14/v2-english-first.wav) and [German candidate](../output/media-benchmarks/local-tts-2026-09-14/v2-german-first.wav). The delivery includes receipts, source scripts, model metadata/hashes and the environment lock, but no model weights or virtual environment. The original model/environment remain in the owned session checkout's ignored `learning-protocol/output/media-benchmarks/local-tts/` directory.

Retry English WAV SHA-256: `7294ab0787e9a7bfb429f47a3e4e5dfe71d431c9ed3d4c1d00aa1ed523077004`.

Retry German WAV SHA-256: `0240b863fbe6e6d0347e797768a8e8bb375979704022c5bcf68e06f7f0b8b5c5`.

Weight hashes:

- `model.safetensors`: `4ab02a20be381700f6e73dbb5efdc424cadf9f1d0652cbffd662872ea41e296a`

- `speech_tokenizer/model.safetensors`: `836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258`
