# Local narration for learning scenes

`learning_media_audio.py` provides two explicit **local** narration engines, both free of network providers and model downloads at run time:

- `macos-say` (baseline): `/usr/bin/say` with an installed system voice (Samantha for English, Anna for German on this host). Availability elsewhere must be checked; a missing voice, wrong language or missing ffmpeg fails rather than switching provider.
- `qwen3-tts-local`: the resident Qwen3-TTS CustomVoice checkpoint (`Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice`), synthesised through the host's Qwen3-TTS runtime interpreter via `scripts/learning_media_qwen_tts_worker.py`. One model load per batch; all scenes are generated in a single call. The checkpoint is the verified local copy (`agentic-voice-verification.json`); no download or upload happens.

The module reads only scene IDs and narration from a lesson JSON file; other lesson fields remain the renderer's responsibility. Voice and language are required and validated per engine before any output directory is created.

```bash
# Baseline
python scripts/learning_media_audio.py --scenes path/to/lesson.json \
  --voice Samantha --language en --engine macos-say \
  --output-dir output/exports/my-new-lesson-audio

# Qwen3-TTS local engine (English speakers: Ryan, Aiden)
python scripts/learning_media_audio.py --scenes path/to/lesson.json \
  --voice Ryan --language en --engine qwen3-tts-local \
  --output-dir output/exports/my-new-lesson-audio-qwen
```

The Qwen3 runtime venv and checkpoint resolve from `LEARNING_QWEN_TTS_PYTHON` and `LEARNING_QWEN_TTS_MODEL` (host-local defaults point at `~/Models/runtimes/agentic-voice-qwen3-tts/bin/python` and `~/Models/speech/Qwen3-TTS-12Hz-1.7B-CustomVoice`). If any engine path is missing the run fails closed with the missing paths named; there is no silent engine substitution. Speakers are limited to the model's CustomVoice set (Vivian, Serena, Uncle_Fu, Dylan, Eric, Ryan, Aiden, Ono_Anna, Sohee; English-native: Ryan, Aiden).

Input accepts a scene array or an object with `scenes: [{"id": "intro", "narration": "Approved spoken text."}]`. Up to 50 scenes and 30,000 total text characters are allowed. Speech-control markup is rejected. The Python entrypoint is `synthesize(scenes, voice, language, output_dir, tail_silence=0.6, rate=165, engine="macos-say")` (the default voice is resolved per engine: Samantha / Ryan).

Outputs must be a new directory under the owning checkout's `learning-protocol/output/`. Existing directories, paths outside that owner, and symlink escapes are rejected. Failed partial outputs remain available for diagnosis and are not overwritten automatically.

The adapter retains the engine's native scene audio (AIFF for say, `engine/` WAVs for Qwen3-TTS at 24 kHz), normalized 48 kHz speech WAV and padded scene WAV files. It combines scenes with ffmpeg into `narration.wav` and creates `cues.json` plus `narration.srt`. Audio is mono, 48 kHz, 16-bit PCM. Each scene includes:

- `start`: scene and speech start in the joined timeline;
- `speech_end`: end of the decoded speech stem, including any voice-generated pauses;
- `end`: scene end after the explicitly appended 0.6 seconds of silence;
- exact frame counts, measured duration, text/audio hashes, peak/RMS and generation latency.

For the Qwen3-TTS engine the receipt additionally records `engine_batch` (model id, device, engine-native sample rate, load/generate seconds, per-scene peaks) and `worker_sha256`. The worker applies a scale-down-only safety limiter (0.99 peak) when a generated scene would otherwise clip; whether it fired is recorded per scene. 24 kHz engine audio is upsampled to the 48 kHz project rate — that is a rate conversion, not new high-frequency detail.

The renderer should use `start/end` for scene assembly and `start/speech_end` for captions. Boundary timing comes from exact PCM frame counts. It is **scene timing, not word or phoneme alignment**. The narrator is offscreen; this does not establish lip sync. Multiline narration is flattened only in subtitles to avoid malformed SRT cues.

Empty/short, effectively silent and clipped/near-full-scale stems fail validation. Joined frame counts must equal the scene totals. These checks establish signal integrity, not pronunciation, factual correctness, accessibility or listening acceptance. The receipt remains `candidate-requires-listening-and-final-mux-review`; inspect the final encoded program with sound and verify its audio duration/hash before promotion.

## Bounded host canaries

Two short September 2026 `say` canaries used the adapter in the owned learning-media session. Samantha English produced 5.743 seconds of padded audio in 0.989 seconds; Anna German produced 7.149 seconds in 0.874 seconds. These timings include per-scene synthesis/conversion/concatenation after voice preflight, not cold installation or a broad performance benchmark. Exact ignored evidence lives in that session checkout's `output/_audio-canary-en/` and `output/_audio-canary-de/`. Neither is an accepted voice-quality claim.

The September 2026 Qwen3-TTS upgrade canary re-rendered the full six-scene Computer Vision *The Human Visual System* narration through the `qwen3-tts-local` engine; its exact timings, hashes and limits are recorded in the acceptance receipt `learning-narration-voice-20260916.json` in the KiroCrew workspace receipts directory. Listening review by the owner is still pending.

Run meaningful local checks with `python -m unittest discover -s tests -p test_learning_media_audio.py`. The integration tests use synthetic tones and a stubbed worker instead of speech and prove PCM/cue assembly plus engine wiring only; the real-engine canaries establish actual local execution.
