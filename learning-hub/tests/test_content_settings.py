"""content settings + preview: the voice GUI's read/write/audition surface."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
from content import api, config  # noqa: E402
from content import lp  # noqa: E402
from content.base import ContentError  # noqa: E402


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    yield tmp_path / "data"


def route(method, parts, payload=None, query=""):
    return content_routes.dispatch_content(None, method, parts, payload, query)


def test_settings_paths_are_content_routes():
    assert content_routes.handles(["content", "settings"]) is True
    assert content_routes.handles(["content", "preview"]) is True


def test_get_settings_reports_effective_values_and_the_offered_engines(data):
    seen = route("GET", ["content", "settings"])
    assert seen["settings"]["narration"]["engine"] == config.DEFAULTS["narration"]["engine"]
    assert seen["settings"]["podcast"] == config.DEFAULTS["podcast"]
    assert [row["engine"] for row in seen["engines"]] == list(api.GUI_ENGINES)
    for row in seen["engines"]:
        assert row["state"] in ("ready", "not-installed", "not-configured", "unsupported-platform", "error")
        assert row["languages"] == list(api.ENGINE_LANGUAGES[row["engine"]])
        assert set(row["voices"]) == {"en", "de"}
    kokoro = next(row for row in seen["engines"] if row["engine"] == api.GUI_ENGINES[0])
    assert kokoro["languages"] == ["en"]                       # English-only, and says so
    chatterbox = next(row for row in seen["engines"] if row["engine"] == api.GUI_ENGINES[1])
    assert chatterbox["languages"] == ["en", "de"]             # carries German
    assert seen["settings"]["narration"]["voice_en"] == config.DEFAULTS["narration"]["voice_en"]


def test_get_settings_does_not_create_a_config_file(data):
    route("GET", ["content", "settings"])
    assert not config.config_path().exists()


def test_post_settings_persists_and_is_read_back(data):
    saved = route("POST", ["content", "settings"],
                  {"narration": {"engine": "kokoro", "voice_en": "af_bella", "rate": 180},
                   "podcast": {"voice_a": "af_heart", "voice_b": "af_bella"}})
    assert saved["saved"] is True
    assert saved["settings"]["narration"]["engine"] == "kokoro-mlx-local"   # alias canonicalised
    assert saved["settings"]["narration"]["voice_en"] == "af_bella"
    assert saved["settings"]["narration"]["rate"] == 180
    on_disk = json.loads(config.config_path().read_text(encoding="utf-8"))
    assert on_disk["narration"]["voice_en"] == "af_bella"
    again = route("GET", ["content", "settings"])["settings"]
    assert again["narration"]["voice_en"] == "af_bella"
    assert again["podcast"]["voice_a"] == "af_heart"


def test_post_settings_merges_instead_of_replacing(data):
    route("POST", ["content", "settings"], {"narration": {"voice_en": "af_heart"}})
    route("POST", ["content", "settings"], {"podcast": {"voice_a": "af_heart", "voice_b": "bf_emma"}})
    stored = json.loads(config.config_path().read_text(encoding="utf-8"))
    assert stored["narration"]["voice_en"] == "af_heart"
    assert stored["podcast"]["voice_b"] == "bf_emma"


@pytest.mark.parametrize("payload,why", [
    ({"image": {"steps": 5}}, "a section this endpoint does not own"),
    ({"narration": {"nope": 1}}, "an unknown key"),
    ({"narration": {"engine": "not-an-engine"}}, "an unknown engine"),
    ({"narration": {"rate": 9000}}, "a rate outside 80-250"),
    ({"narration": {"tail_silence": 9}}, "a tail silence outside 0-3"),
    ({"narration": {"voice_en": "bad voice!"}}, "a voice name that is not allowed"),
    ("nope", "a payload that is not an object"),
])
def test_post_settings_refuses_bad_input(data, payload, why):
    # Route-level refusals raise ValueError; ContentError (from the api) is a subclass.
    with pytest.raises(ValueError):
        route("POST", ["content", "settings"], payload)
    assert not config.config_path().exists(), f"{why} must not write a config file"


@pytest.mark.parametrize("payload,why", [
    ({"engine": "macos-say", "voice": "Samantha", "language": "en", "text": "hello"}, "an engine the GUI does not offer"),
    ({"engine": "kokoro", "voice": "af_heart", "language": "de", "text": "hallo"}, "a language Kokoro cannot speak"),
    ({"engine": "kokoro", "voice": "not-a-voice", "language": "en", "text": "hi"}, "an invalid voice"),
    ({"engine": "kokoro", "voice": "af_heart", "language": "en", "text": ""}, "empty text"),
    ({"engine": "kokoro", "voice": "af_heart", "language": "en", "text": "x" * (api.PREVIEW_MAX_CHARS + 1)}, "text over the cap"),
    ({}, "a payload with no engine"),
])
def test_preview_refuses_bad_input(data, payload, why):
    with pytest.raises(ValueError):
        route("POST", ["content", "preview"], payload)


def test_preview_paths_are_content_routes():
    assert content_routes.handles(["content", "previews"]) is True


def test_unknown_preview_id_is_refused(data):
    with pytest.raises(ValueError):
        route("GET", ["content", "previews", "pv-deadbeef"])
    with pytest.raises(ValueError):
        route("GET", ["content", "previews", "../../etc/passwd"])
    with pytest.raises(ValueError):
        route("GET", ["content", "previews", "pv-deadbeef", "audio"])


def test_start_preview_refuses_bad_input_without_queuing_anything(data):
    with pytest.raises(ValueError):
        route("POST", ["content", "previews"], {"engine": "macos-say", "voice": "Samantha",
                                                "language": "en", "text": "hi"})
    assert not (config.content_root() / ".preview").exists()


def test_settings_query_and_unknown_methods_are_refused(data):
    with pytest.raises(ValueError):
        route("GET", ["content", "settings"], None, "extra=1")


def test_delivery_defaults_exist_and_are_validated(data):
    seen = route("GET", ["content", "settings"])["settings"]["narration"]
    for key, expected in (("speed", 1.0), ("exaggeration", 0.5), ("cfg_weight", 0.5), ("temperature", 0.8)):
        assert seen[key] == expected
    saved = route("POST", ["content", "settings"],
                  {"narration": {"speed": 1.2, "exaggeration": 0.9, "cfg_weight": 0.3, "temperature": 1.1}})
    got = saved["settings"]["narration"]
    assert (got["speed"], got["exaggeration"], got["cfg_weight"], got["temperature"]) == (1.2, 0.9, 0.3, 1.1)


@pytest.mark.parametrize("payload", [
    {"narration": {"speed": 9}}, {"narration": {"speed": 0.1}},
    {"narration": {"exaggeration": 5}}, {"narration": {"cfg_weight": 2}},
    {"narration": {"temperature": 0}},
])
def test_delivery_out_of_range_is_refused(data, payload):
    with pytest.raises(ValueError):
        route("POST", ["content", "settings"], payload)


def test_each_engine_advertises_only_the_controls_it_reads(data):
    rows = {row["engine"]: row for row in route("GET", ["content", "settings"])["engines"]}
    assert rows["kokoro-mlx-local"]["controls"] == ["speed"]
    # Chatterbox's `speed` is NOT here: the app passes it to the worker, which accepts it, but the
    # installed MLX port ignores it -- measured flat at 0.70 / 1.00 / 1.30 (identical durations, sizes
    # and pitch). Offering a knob that changes nothing is the thing this test exists to prevent.
    assert rows["chatterbox-mlx-local"]["controls"] == ["exaggeration", "cfg_weight", "temperature"]
    # Qwen3-TTS takes direction as words, and its speakers are the checkpoint's own list.
    assert rows["qwen3-tts-local"]["controls"] == ["instruct"]
    assert rows["qwen3-tts-local"]["languages"] == ["en", "de"]
    assert rows["qwen3-tts-local"]["voices"]["en"] == list(lp.audio().QWEN_TTS_SPEAKERS)
    assert rows["qwen3-tts-local"]["voices"]["en"][0] == "Vivian"   # the checkpoint's own order
    assert rows["qwen3-tts-local"]["voices"]["de"] == rows["qwen3-tts-local"]["voices"]["en"]
    # Higgs is a reference-clip engine like Chatterbox, and reads only the sampling temperature.
    assert rows["higgs-mlx-local"]["controls"] == ["temperature"]
    assert rows["higgs-mlx-local"]["languages"] == ["en", "de"]
    # VoxCPM2 clones a clip like Higgs but reads direction in words, like Qwen3-TTS.
    assert rows["voxcpm2-mlx-local"]["controls"] == ["instruct"]
    assert rows["voxcpm2-mlx-local"]["languages"] == ["en", "de"]
    assert [row["engine"] for row in route("GET", ["content", "settings"])["engines"]] == list(api.GUI_ENGINES)


def test_the_delivery_presets_are_offered_from_the_one_config_table(data):
    """The popup's preset row reads the one table, and it is the table the pipeline reads."""
    seen = route("GET", ["content", "settings"])["delivery_presets"]
    assert seen == config.DELIVERY_PRESETS
    assert seen["warm"] == {"speed": 1.0, "exaggeration": 0.5, "cfg_weight": 0.5, "temperature": 0.8,
                            "instruct": config.DELIVERY_PRESETS["warm"]["instruct"]}
    for values in seen.values():
        assert set(values) == {"speed", "exaggeration", "cfg_weight", "temperature", "instruct"}
        assert values["instruct"].strip()          # a preset always says how it should sound


@pytest.mark.parametrize("name", sorted(config.DELIVERY_PRESETS))
def test_every_preset_knob_value_passes_the_knobs_own_validation(data, name):
    """A preset is a convenience over the knobs: its values must be values the knobs accept."""
    values = config.DELIVERY_PRESETS[name]
    saved = route("POST", ["content", "settings"], {"narration": dict(values)})["settings"]["narration"]
    assert {key: saved[key] for key in values} == values
    assert "preset" not in config.config_path().read_text(encoding="utf-8")


def test_a_preset_is_never_a_setting_of_its_own(data):
    """No second source of truth: a preset name cannot be stored beside the knobs it writes."""
    with pytest.raises(ValueError):
        route("POST", ["content", "settings"], {"narration": {"preset": "calm"}})
    with pytest.raises(ValueError):
        route("POST", ["content", "settings"], {"narration": {"delivery": "calm"}})
    with pytest.raises(ValueError):
        route("POST", ["content", "settings"], {"delivery_presets": {"calm": {"speed": 1}}})
    assert not config.config_path().exists()


# ---------------------------------------------------------------- the audition (owner-reported bug)
# "fix this error on the preview voices": previewing Higgs or VoxCPM2 always failed, on both routes
# and in both languages, because the preview built its OWN worker command line and that copy ran both
# engines on the Kokoro runtime with a Kokoro flag -- the learner was shown the worker's argparse
# error. The audition now goes through the narration backend, the same call a render makes.

def _ready(monkeypatch):
    """Every engine advertised as ready with a usable voice, so the test is about the preview path
    rather than about which engines this particular machine has installed."""
    monkeypatch.setattr(api.narration, "engine_probe", lambda engine: ("ready", "", None, None))
    # api.py imported the name directly, so that is the one the route calls
    monkeypatch.setattr(api, "voice_problem", lambda engine, voice: None)


def test_a_preview_renders_through_the_narration_backend_for_that_engine(data, monkeypatch):
    _ready(monkeypatch)
    seen = []

    class FakeNarration:
        def speak(self, lines, language, out_dir, **kwargs):
            seen.append({"engine": kwargs.get("engine"), "language": language,
                         "voice": lines[0]["voice"], "text": lines[0]["text"], **kwargs})
            clip = Path(out_dir) / "preview-001.wav"
            clip.write_bytes(b"RIFF....WAVE")
            return {"cues": [{"id": "preview", "audio_path": clip.name, "seconds": 0.5}]}

    monkeypatch.setattr(api.narration, "Narration", lambda *a, **k: FakeNarration())
    for engine in ("kokoro-mlx-local", "chatterbox-mlx-local", "qwen3-tts-local",
                   "higgs-mlx-local", "voxcpm2-mlx-local"):
        answer = route("POST", ["content", "preview"],
                       {"engine": engine, "voice": "SomeVoice", "language": "en", "text": "A short line."})
        try:
            assert answer.content_type == "audio/wav" and answer.body() == b"RIFF....WAVE"
        finally:
            answer.close()
    assert [row["engine"] for row in seen] == ["kokoro-mlx-local", "chatterbox-mlx-local",
                                              "qwen3-tts-local", "higgs-mlx-local", "voxcpm2-mlx-local"]
    # and the preview carries the learner's own saved delivery rather than a second set of defaults
    assert all(row["tail_silence"] == 0 for row in seen)
    assert all(isinstance(row["rate"], int) for row in seen)


def test_a_preview_refusal_keeps_the_sentence_the_backend_wrote(data, monkeypatch):
    """A refusal is an answer, not a crash: what the learner sees is the backend's own sentence."""
    _ready(monkeypatch)
    sentence = "Dia takes its two speakers in one pass; it cannot narrate a single audition line."

    class Refusing:
        def speak(self, lines, language, out_dir, **kwargs):
            raise ContentError(sentence)

    monkeypatch.setattr(api.narration, "Narration", lambda *a, **k: Refusing())
    with pytest.raises(ContentError) as caught:
        route("POST", ["content", "preview"],
              {"engine": "higgs-mlx-local", "voice": "SomeVoice", "language": "en", "text": "A line."})
    assert str(caught.value) == sentence


def test_an_unexpected_preview_failure_is_plain_for_the_learner_and_keeps_its_reason(data, monkeypatch):
    """Two things the record must always do: say something a learner can read, and reach a terminal
    state -- the popup polls it, so a record left `running` is two minutes of waiting for nothing."""
    _ready(monkeypatch)

    def boom(*args, **kwargs):
        raise RuntimeError("worker exploded")

    monkeypatch.setattr(api, "_render_line", boom)
    root = config.content_root() / api.PREVIEW_ROOT
    directory = root / "pv-01234567"
    directory.mkdir(parents=True)
    api._render_preview_worker(directory, "higgs-mlx-local", "SomeVoice", "en", "A line.")
    state = json.loads((directory / "state.json").read_text(encoding="utf-8"))
    assert state["state"] == "failed"
    assert state["error"] == "The higgs-mlx-local preview could not be made on this computer."
    assert "worker exploded" not in state["error"]
    assert "RuntimeError: worker exploded" in state["diagnostic"]


def test_kokoro_offers_only_the_voices_its_own_loader_can_open(data, tmp_path, monkeypatch):
    """Measured on this machine: the model directory held 54 Kokoro voices while the engine's own
    cached copy held 2, so 52 offered voices could only fail -- with the hub's "snapshot is
    incomplete" text. The offer now matches what the loader can open, and a machine with no such
    cache keeps the whole directory."""
    import re
    model = tmp_path / "kokoro-82m"
    (model / "voices").mkdir(parents=True)
    for name in ("af_heart", "af_bella", "af_alloy"):
        (model / "voices" / f"{name}.safetensors").write_bytes(b"x")

    class FakeAudio:
        ENGINE_KOKORO = "kokoro-mlx-local"
        KOKORO_VOICE = re.compile(r"[a-z]{2}_[a-z]+")

        @staticmethod
        def kokoro_model():
            return str(model)

    monkeypatch.setattr(api.lp, "audio", lambda: FakeAudio())
    cache = tmp_path / "hub"
    (cache / "models--prince-canuma--Kokoro-82M" / "snapshots" / "abc" / "voices").mkdir(parents=True)
    for name in ("af_heart", "af_bella"):
        (cache / "models--prince-canuma--Kokoro-82M" / "snapshots" / "abc" / "voices"
         / f"{name}.safetensors").write_bytes(b"x")
    monkeypatch.setenv("HF_HUB_CACHE", str(cache))
    assert api._engine_voices("kokoro-mlx-local")["en"] == ["af_bella", "af_heart"]

    # A machine whose loader reads the model directory (no cache to read) keeps every voice.
    monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path / "nowhere"))
    assert api._engine_voices("kokoro-mlx-local")["en"] == ["af_alloy", "af_bella", "af_heart"]


def test_a_worker_that_exits_non_zero_is_plain_for_the_learner_and_keeps_its_reason(data, monkeypatch):
    """A worker's own complaint is a diagnostic, not a sentence for a learner: what is shown names
    the engine and says what to try, and the raw text stays in the record beside it."""
    _ready(monkeypatch)
    raw = ("python failed (rc=1): kokoro-worker: generation failed for 'preview': "
           "IncompleteSnapshotError: The cached snapshot for 'prince-canuma/Kokoro-82M' is incomplete")

    def die(*args, **kwargs):
        raise ContentError(raw)

    monkeypatch.setattr(api, "_render_line", die)
    directory = config.content_root() / api.PREVIEW_ROOT / "pv-89abcdef"
    directory.mkdir(parents=True)
    api._render_preview_worker(directory, "kokoro-mlx-local", "af_alloy", "en", "A line.")
    state = json.loads((directory / "state.json").read_text(encoding="utf-8"))
    assert state["state"] == "failed"
    assert "IncompleteSnapshotError" not in state["error"]
    assert state["error"] == ("The kokoro-mlx-local engine could not narrate this line on this "
                              "computer. Pick another voice or engine.")
    assert "IncompleteSnapshotError" in state["diagnostic"]


def test_every_engine_the_popup_offers_says_what_its_delivery_actually_does(data):
    """The voice dialog shows this line beside the engine, so it must exist for every engine offered --
    a control whose effect the learner only discovers in the audio is the thing being avoided. The
    words come from the renders recorded in docs/MEDIA_WRITING_RULES.md."""
    rows = {row["engine"]: row for row in route("GET", ["content", "settings"])["engines"]}
    for engine in api.GUI_ENGINES:
        note = rows[engine].get("delivery_note")
        assert isinstance(note, str) and len(note) > 40, (engine, note)
        assert "Measured here" in note or "not applied" in note or "reads no delivery preset" in note
    # the three findings that changed behaviour or copy are stated plainly
    assert "speed setting of the installed runtime is ignored" in rows["chatterbox-mlx-local"]["delivery_note"]
    assert "not a pace request" in rows["qwen3-tts-local"]["delivery_note"]
    assert "not applied" in rows["dia-mlx-local"]["delivery_note"]
