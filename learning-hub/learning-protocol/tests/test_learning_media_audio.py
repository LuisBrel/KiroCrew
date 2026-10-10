"""Narration validation, output ownership and exact PCM timing checks."""
from array import array
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import subprocess
from unittest.mock import patch
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import learning_media_audio as audio
import learning_media_kokoro_worker as kokoro_worker
import learning_media_qwen_tts_worker as worker
from tests.host_caps import symlink_to


class AudioTests(unittest.TestCase):
    def setUp(self):
        # prepare_output() only accepts subdirectories of LP_ROOT/output, so point LP_ROOT at a temp root
        # that has its own output/ instead of writing inside the real Learning Protocol output/.
        lp_root = tempfile.TemporaryDirectory(prefix="_audio-root-")
        self.addCleanup(lp_root.cleanup)
        root_patch = patch.object(audio, "LP_ROOT", Path(lp_root.name).resolve())
        root_patch.start(); self.addCleanup(root_patch.stop)
        (audio.LP_ROOT / "output").mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=audio.LP_ROOT / "output", prefix="_audio-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def wav(self, path, amplitude=2000, frames=9600):
        samples = array("h", (int(amplitude * math.sin(i * .13)) for i in range(frames)))
        if sys.byteorder != "little": samples.byteswap()
        with wave.open(str(path), "wb") as stream:
            stream.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            stream.writeframes(samples.tobytes())

    def test_scene_validation_preserves_only_spoken_contract(self):
        self.assertEqual(audio.validate_scenes({"title":"Lesson", "scenes":[{"id":"one", "narration":" Hello ", "visual":"ignored"}]}), [{"id":"one", "narration":"Hello"}])
        for rows in [[], [{"id":"one", "narration":" "}], [{"id":"../escape", "narration":"Hello"}], [{"id":"one", "narration":"[[rate 1]] hello"}], [{"id":"one","narration":"A"},{"id":"one","narration":"B"}]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError): audio.validate_scenes(rows)

    def test_output_cannot_escape_or_overwrite(self):
        target = audio.prepare_output(self.directory / "new")
        self.assertTrue(target.is_dir())
        with self.assertRaises(FileExistsError): audio.prepare_output(target)
        with self.assertRaises(ValueError): audio.prepare_output(audio.LP_ROOT / "outside")
        alias = self.directory / "alias"
        symlink_to(alias, self.directory, target_is_directory=True)
        with self.assertRaises(ValueError): audio.prepare_output(alias / "escape")

    def test_pcm_measurement_rejects_silence_and_clipping(self):
        target = self.directory / "tone.wav"
        self.wav(target)
        measured = audio.inspect_wav(target)
        self.assertEqual(measured["frames"],9600)
        self.assertEqual(measured["duration"],0.2)
        self.wav(target, amplitude=0)
        with self.assertRaisesRegex(ValueError,"silent"): audio.inspect_wav(target)
        with wave.open(str(target),"wb") as stream:
            stream.setparams((1,2,48000,0,"NONE","not compressed"));stream.writeframes(array("h",[32767]*9600).tobytes())
        with self.assertRaisesRegex(ValueError,"clipped"): audio.inspect_wav(target)

    def test_explicit_voice_language_required(self):
        with patch.object(audio,"voices",return_value={"Samantha":"en_US"}):
            with self.assertRaisesRegex(ValueError,"matching"): audio.synthesize([{"id":"one","narration":"Hallo"}],"Samantha","de",self.directory / "rejected")
        self.assertFalse((self.directory / "rejected").exists())

    @unittest.skipUnless(shutil.which("ffmpeg"),"ffmpeg required for bounded PCM integration")
    def test_joined_audio_cues_and_padding_match_exact_frames(self):
        real_run=audio.run
        def fake_say(args, **kwargs):
            if args[0]=="/usr/bin/say":
                self.wav(Path(args[args.index("-o")+1]));return None
            return real_run(args,**kwargs)
        with patch.object(audio,"voices",return_value={"Test":"en_US"}),patch.object(audio,"run",side_effect=fake_say):
            result=audio.synthesize([{"id":"a","narration":"First scene."},{"id":"b","narration":"Second scene."}],"Test","en",self.directory / "joined",tail_silence=.6)
        self.assertEqual(result["total_frames"],76800)
        self.assertEqual(result["scenes"][0]["speech_end"],.2)
        self.assertEqual(result["scenes"][0]["end"],.8)
        self.assertEqual(result["scenes"][1]["start"],.8)
        self.assertEqual(result["scenes"][1]["speech_end"],1.)
        self.assertFalse(result["phoneme_alignment"])
        self.assertIn("00:00:00,800 --> 00:00:01,000",(self.directory / "joined/narration.srt").read_text())
        self.assertEqual(audio.sha256(self.directory / "joined/narration.wav"), result["audio_sha256"])

    def test_unknown_engine_rejected_before_output(self):
        with self.assertRaisesRegex(ValueError, "Unsupported narration engine"):
            audio.synthesize([{"id": "one", "narration": "Hello"}], "Samantha", "en",
                             self.directory / "unsupported", engine="nope")
        self.assertFalse((self.directory / "unsupported").exists())

    def test_qwen_engine_requires_supported_speaker(self):
        with self.assertRaisesRegex(ValueError, "Qwen3-TTS speaker"):
            audio.synthesize([{"id": "one", "narration": "Hello"}], "Samantha", "en",
                             self.directory / "rejected", engine=audio.ENGINE_QWEN3_TTS)
        self.assertFalse((self.directory / "rejected").exists())

    def test_qwen_engine_fails_closed_without_runtime(self):
        # The engine runtime is what is missing here; ffmpeg's presence on the host must not
        # decide which refusal is reported (ffmpeg is checked first, and Windows has none).
        with patch.object(audio, "qwen_tts_python",
                          return_value=str(self.directory / "missing-python")), \
                patch.object(audio.shutil, "which", return_value=str(self.directory / "ffmpeg")):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                audio.synthesize([{"id": "one", "narration": "Hello"}], "Ryan", "en",
                                 self.directory / "no-runtime",
                                 engine=audio.ENGINE_QWEN3_TTS)
        self.assertFalse((self.directory / "no-runtime").exists())

    def test_kokoro_engine_rejects_unsupported_voice_before_output(self):
        with self.assertRaisesRegex(ValueError, "Kokoro narrator voice"):
            audio.synthesize([{"id": "one", "narration": "Hello"}], "Samantha", "en",
                             self.directory / "kokoro-rejected", engine=audio.ENGINE_KOKORO)
        self.assertFalse((self.directory / "kokoro-rejected").exists())

    def test_kokoro_engine_is_qualified_for_english_only(self):
        with self.assertRaisesRegex(ValueError, "en selection only"):
            audio.synthesize([{"id": "one", "narration": "Hallo"}], "af_heart", "de",
                             self.directory / "kokoro-de", engine=audio.ENGINE_KOKORO)
        self.assertFalse((self.directory / "kokoro-de").exists())

    def test_kokoro_engine_fails_closed_without_runtime(self):
        with patch.object(audio, "kokoro_python",
                          return_value=str(self.directory / "missing-python")), \
                patch.object(audio.shutil, "which", return_value=str(self.directory / "ffmpeg")):
            with self.assertRaisesRegex(ValueError, "Kokoro narration engine unavailable"):
                audio.synthesize([{"id": "one", "narration": "Hello"}], "af_heart", "en",
                                 self.directory / "kokoro-no-runtime",
                                 engine=audio.ENGINE_KOKORO)
        self.assertFalse((self.directory / "kokoro-no-runtime").exists())

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required for bounded PCM integration")
    def test_kokoro_engine_batch_pipeline_matches_measured_frames(self):
        """The Kokoro engine keeps the exact frame/cue contract of the say baseline."""
        real_run = audio.run
        worker_calls = []

        def fake_run(args, **kwargs):
            if args[0] == "/usr/bin/true":  # the stubbed runtime interpreter
                worker_calls.append(list(args))
                out_dir = Path(args[args.index("--out-dir") + 1])
                out_dir.mkdir(parents=True, exist_ok=True)
                for index in range(1, 3):
                    samples = array("h", (int(2000 * math.sin(i * .13)) for i in range(4800)))
                    if sys.byteorder != "little": samples.byteswap()
                    with wave.open(str(out_dir / f"scene-{index:03d}.wav"), "wb") as stream:
                        stream.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                        stream.writeframes(samples.tobytes())
                return subprocess.CompletedProcess(args, 0, stdout=json.dumps({
                    "engine": "kokoro-mlx-local",
                    "model_id": "prince-canuma/Kokoro-82M",
                    "model_dir": str(self.directory), "speaker": "af_heart",
                    "language": "en", "device": "mlx", "sample_rate": 24000,
                    "load_seconds": 0.3, "generate_seconds": 1.2, "scenes": [],
                }) + "\n", stderr="")
            return real_run(args, **kwargs)

        with patch.object(audio, "kokoro_python", return_value="/usr/bin/true"), \
             patch.object(audio, "kokoro_model", return_value=str(self.directory)), \
             patch.object(audio, "run", side_effect=fake_run):
            result = audio.synthesize(
                [{"id": "a", "narration": "First scene."},
                 {"id": "b", "narration": "Second scene."}],
                "af_heart", "en", self.directory / "kokoro-joined", tail_silence=.6,
                engine=audio.ENGINE_KOKORO)
        self.assertEqual(result["engine"], "kokoro-mlx-local")
        self.assertEqual(result["voice"], "af_heart")
        self.assertIsNone(result["voice_locale"])
        self.assertIsNone(result["rate_wpm"])
        self.assertEqual(result["total_frames"], 76800)
        self.assertEqual(result["scenes"][0]["speech_end"], .2)
        self.assertEqual(result["scenes"][1]["start"], .8)
        self.assertEqual(result["scenes"][1]["speech_end"], 1.)
        self.assertFalse(result["phoneme_alignment"])
        self.assertEqual(result["engine_batch"]["engine_sample_rate"], 24000)
        self.assertEqual(result["engine_batch"]["model_id"], "prince-canuma/Kokoro-82M")
        self.assertTrue(worker_calls)
        self.assertEqual(worker_calls[0][worker_calls[0].index("--voice") + 1], "af_heart")
        self.assertEqual(worker_calls[0][worker_calls[0].index("--language") + 1], "en")
        self.assertIn("00:00:00,800 --> 00:00:01,000",
                      (self.directory / "kokoro-joined/narration.srt").read_text())
        self.assertEqual(audio.sha256(self.directory / "kokoro-joined/narration.wav"),
                         result["audio_sha256"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required for bounded PCM integration")
    def test_qwen_engine_batch_pipeline_matches_measured_frames(self):
        """The qwen engine keeps the exact frame/cue contract of the say baseline."""
        real_run = audio.run
        worker_calls = []

        def fake_run(args, **kwargs):
            if args[0] == "/usr/bin/true":  # the stubbed runtime interpreter
                worker_calls.append(list(args))
                out_dir = Path(args[args.index("--out-dir") + 1])
                out_dir.mkdir(parents=True, exist_ok=True)
                for index in range(1, 3):
                    samples = array("h", (int(2000 * math.sin(i * .13)) for i in range(4800)))
                    if sys.byteorder != "little": samples.byteswap()
                    with wave.open(str(out_dir / f"scene-{index:03d}.wav"), "wb") as stream:
                        stream.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                        stream.writeframes(samples.tobytes())
                return subprocess.CompletedProcess(args, 0, stdout=json.dumps({
                    "engine": "qwen3-tts-local",
                    "model_id": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
                    "model_dir": str(self.directory), "speaker": "Ryan", "language": "en",
                    "device": "mps", "sample_rate": 24000, "load_seconds": 1.0,
                    "generate_seconds": 2.0, "scenes": [],
                }) + "\n", stderr="")
            return real_run(args, **kwargs)

        with patch.object(audio, "qwen_tts_python", return_value="/usr/bin/true"), \
             patch.object(audio, "qwen_tts_model", return_value=str(self.directory)), \
             patch.object(audio, "run", side_effect=fake_run):
            result = audio.synthesize(
                [{"id": "a", "narration": "First scene."},
                 {"id": "b", "narration": "Second scene."}],
                "Ryan", "en", self.directory / "qwen-joined", tail_silence=.6,
                engine=audio.ENGINE_QWEN3_TTS)
        self.assertEqual(result["engine"], "qwen3-tts-local")
        self.assertEqual(result["voice"], "Ryan")
        self.assertIsNone(result["voice_locale"])
        self.assertIsNone(result["rate_wpm"])
        self.assertEqual(result["total_frames"], 76800)
        self.assertEqual(result["scenes"][0]["speech_end"], .2)
        self.assertEqual(result["scenes"][1]["start"], .8)
        self.assertEqual(result["scenes"][1]["speech_end"], 1.)
        self.assertFalse(result["phoneme_alignment"])
        self.assertEqual(result["engine_batch"]["engine_sample_rate"], 24000)
        self.assertEqual(result["engine_batch"]["model_id"],
                         "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
        self.assertTrue(worker_calls)
        self.assertEqual(worker_calls[0][worker_calls[0].index("--speaker") + 1], "Ryan")
        self.assertEqual(worker_calls[0][worker_calls[0].index("--language") + 1], "en")
        self.assertIn("00:00:00,800 --> 00:00:01,000",
                      (self.directory / "qwen-joined/narration.srt").read_text())
        self.assertEqual(audio.sha256(self.directory / "qwen-joined/narration.wav"),
                         result["audio_sha256"])


class QwenWorkerTests(unittest.TestCase):
    """The worker validates its request before any heavy import (no torch needed)."""

    def test_worker_rejects_unknown_speaker(self):
        self.assertEqual(worker.main([
            "--model", "/nonexistent", "--scenes", "/nonexistent.json",
            "--out-dir", "/nonexistent-out", "--speaker", "Samantha",
            "--language", "en",
        ]), 2)

    def test_worker_rejects_missing_model_directory(self):
        self.assertEqual(worker.main([
            "--model", "/nonexistent", "--scenes", "/nonexistent.json",
            "--out-dir", "/nonexistent-out", "--speaker", "Ryan",
            "--language", "en",
        ]), 2)

    def test_worker_rejects_unsupported_language(self):
        with self.assertRaises(SystemExit) as context:
            worker.main([
                "--model", "/nonexistent", "--scenes", "/nonexistent.json",
                "--out-dir", "/nonexistent-out", "--speaker", "Ryan",
                "--language", "fr",
            ])
        self.assertEqual(context.exception.code, 2)


class KokoroWorkerTests(unittest.TestCase):
    """The worker validates its request before any heavy import (no mlx needed)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def model_dir(self, with_voice=True):
        model = self.directory / "kokoro"
        (model / "voices").mkdir(parents=True)
        (model / "config.json").write_text("{}")
        if with_voice:
            (model / "voices" / "af_heart.safetensors").write_bytes(b"stub")
        return model

    def test_worker_rejects_unknown_voice_name(self):
        self.assertEqual(kokoro_worker.main([
            "--model", str(self.model_dir()), "--scenes", str(self.directory / "s.json"),
            "--out-dir", str(self.directory / "out"), "--voice", "Samantha",
            "--language", "en",
        ]), 2)

    def test_worker_rejects_missing_voice_file(self):
        self.assertEqual(kokoro_worker.main([
            "--model", str(self.model_dir(with_voice=False)),
            "--scenes", str(self.directory / "s.json"),
            "--out-dir", str(self.directory / "out"), "--voice", "af_heart",
            "--language", "en",
        ]), 2)

    def test_worker_rejects_missing_model_directory(self):
        self.assertEqual(kokoro_worker.main([
            "--model", str(self.directory / "nonexistent"),
            "--scenes", str(self.directory / "s.json"),
            "--out-dir", str(self.directory / "out"), "--voice", "af_heart",
            "--language", "en",
        ]), 2)

    def test_worker_rejects_unsupported_language(self):
        with self.assertRaises(SystemExit) as context:
            kokoro_worker.main([
                "--model", str(self.model_dir()), "--scenes", str(self.directory / "s.json"),
                "--out-dir", str(self.directory / "out"), "--voice", "af_heart",
                "--language", "de",
            ])
        self.assertEqual(context.exception.code, 2)

    def test_worker_voice_lang_code(self):
        self.assertEqual(kokoro_worker._voice_lang_code("am_michael"), "a")
        self.assertEqual(kokoro_worker._voice_lang_code("bm_george"), "b")
        with self.assertRaisesRegex(ValueError, "unsupported Kokoro voice"):
            kokoro_worker._voice_lang_code("zz_nope")


if __name__ == "__main__": unittest.main()
