"""Narrated slides: kind narrated-slides, never registered as generated video, images from this course only.

Offline. Real NarratedSlides + real Narration over ``FakeRun`` (fake say,
ffmpeg, ffprobe); the real ffmpeg case is skipped off a Mac with ffmpeg.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import api, config, fakes, jobs, narration, registry, runner, slides  # noqa: E402
from content.base import ContentError  # noqa: E402
from content.narration import Narration  # noqa: E402
from content.slides import KIND, LABEL, NarratedSlides  # noqa: E402

LP_OUTPUT = ROOT / "learning-protocol" / "output"
REAL = sys.platform == "darwin" and Path(narration.SAY).is_file() and shutil.which("ffmpeg") \
    and shutil.which("ffprobe")


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    previous = registry.use(launcher=runner.execute)
    yield tmp_path / "data"
    registry.restore(previous)


@pytest.fixture
def mac(monkeypatch):
    real = narration._is_file
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    monkeypatch.setattr(narration, "_is_file", lambda path: str(path) == narration.SAY or real(path))
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")


def image_job(course="computer-vision"):
    """A completed (fake) image job in *course*."""
    previous = registry.use({"image": fakes.FakeStatus("image", "ready")})
    brief = api.save_script(course, "image-brief", {"prompt": "edge detection", "alt": "Sobel edges"})
    job = api.request(course, brief["script_id"], "image")
    registry.restore(previous)
    assert job["status"] == "completed"
    return job["job_id"]


def deck(image_job_id=None):
    first = {"id": "s1", "narration": "Edges are where brightness changes fast."}
    if image_job_id:
        first["image"] = {"job_id": image_job_id}
    return {"title": "Edges", "language": "en",
            "slides": [first, {"id": "s2", "narration": "A gradient measures that change.",
                               "image": {"color": "#0B3D91"}}]}


def test_status_needs_ffmpeg_ffprobe_and_narration(data, monkeypatch):
    registry.use({"narration": fakes.FakeStatus("narration", "unsupported-platform")})
    assert NarratedSlides().status()["state"] == "unsupported-platform"
    registry.use({"narration": fakes.FakeStatus("narration", "ready")})
    monkeypatch.setattr(config, "_which", lambda name: None if name == "ffprobe" else "/opt/ffmpeg")
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    row = NarratedSlides().status()
    assert row["state"] == "not-installed" and "ffprobe" in row["detail"] and row["fix"] == "brew install ffmpeg"
    monkeypatch.setattr(narration, "_platform", lambda: "win32")
    row = NarratedSlides().status()
    assert row["state"] == "not-installed" and row["detail"] == "ffprobe not on PATH; they mux and check the slides."
    assert row["fix"] == narration.FFMPEG_FIX_WINDOWS and "tools.ffprobe" in row["fix"]
    monkeypatch.setattr(config, "_which", lambda name: None)
    assert NarratedSlides().status()["detail"] == "ffmpeg and ffprobe not on PATH; they mux and check the slides."
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    registry.use({"narration": fakes.FakeStatus("narration", "not-configured")})
    assert NarratedSlides().status()["state"] == "not-configured"
    registry.use({"narration": fakes.FakeStatus("narration", "ready")})
    row = NarratedSlides().status()
    assert row["state"] == "ready" and LABEL in row["detail"] and row["backend"] == KIND


@pytest.mark.parametrize("change", [
    {"slides": []},
    {"slides": [{"id": "s1", "narration": "x", "image": {"job_id": "../etc"}}]},
    {"slides": [{"id": "s1", "narration": "x", "image": {"color": "red"}}]},
    {"slides": [{"id": "s1", "narration": "x", "image": {"path": "/etc/passwd"}}]},
    {"slides": [{"id": "s1", "narration": "x", "video": "clip.mp4"}]},
    {"slides": [{"id": f"s{i}", "narration": "x"} for i in range(31)]},
])
def test_bad_slide_scripts_are_refused(data, change):
    with pytest.raises(ContentError):
        api.save_script("computer-vision", "slides", {**deck(), **change})


def test_a_deck_renders_as_narrated_slides_never_as_generated_video(data, mac):
    picture = image_job()
    run = fakes.FakeRun()
    registry.use({"narration": Narration(run=run), "narrated-slides": NarratedSlides(run=run)})
    before = LP_OUTPUT.exists() and sorted(p.name for p in LP_OUTPUT.iterdir())
    script = api.save_script("computer-vision", "slides", deck(picture))
    job = api.request("computer-vision", script["script_id"], "narrated-slides")
    assert job["status"] == "completed", job
    assert job["kind"] == KIND and job["backend"] == KIND
    assert set(job["outputs"]) == {"video", "subtitles", "audio", "manifest", "receipt"}
    folder = data / "content" / "computer-vision" / job["job_id"]
    manifest = json.loads((folder / "slides.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == KIND and manifest["generated_video"] is False
    assert manifest["registered_in_video_catalogue"] is False and manifest["label"] == LABEL
    assert [s["image"] for s in manifest["slides"]] == [picture, "#0b3d91"]
    receipt = json.loads((folder / "receipt.json").read_text(encoding="utf-8"))
    assert receipt["kind"] == KIND
    loops = [c for c in run.calls if "-loop" in c]
    assert len(loops) == 2 and loops[0][loops[0].index("-i") + 1].endswith("image.png")
    assert sum(1 for c in run.calls if c[0].endswith("ffprobe")) == 1
    assert (LP_OUTPUT.exists() and sorted(p.name for p in LP_OUTPUT.iterdir())) == before
    assert not any("register_learning_media" in name for name in sys.modules)


def test_slide_images_must_be_completed_image_jobs_of_this_course(data, mac):
    elsewhere = image_job("python")
    registry.use({"narration": Narration(run=fakes.FakeRun()),
                  "narrated-slides": NarratedSlides(run=fakes.FakeRun())})
    script = api.save_script("computer-vision", "slides", deck(elsewhere))
    with pytest.raises(ContentError, match="not a completed image job of this course"):
        api.request("computer-vision", script["script_id"], "narrated-slides")
    unfinished = jobs.create("computer-vision", "image", {"kind": "image"}, deadline_seconds=60)["job_id"]
    settings = data / "content" / "config.json"
    settings.write_text(json.dumps({"jobs": {"max_concurrent": 2}}), encoding="utf-8")
    script = api.save_script("computer-vision", "slides", deck(unfinished))
    with pytest.raises(ContentError, match="not a completed image job of this course"):
        api.request("computer-vision", script["script_id"], "narrated-slides")


def test_an_image_changed_after_the_request_fails_the_render(data, mac):
    picture = image_job()
    run = fakes.FakeRun()
    registry.use({"narration": Narration(run=run), "narrated-slides": NarratedSlides(run=run)},
                 launcher=lambda job_id: None)
    script = api.save_script("computer-vision", "slides", deck(picture))
    job = api.request("computer-vision", script["script_id"], "narrated-slides")
    (data / "content" / "computer-vision" / picture / "image.png").write_bytes(b"tampered")
    assert runner.execute(job["job_id"])["status"] == "failed"


def test_the_backend_never_touches_the_video_catalogue():
    source = (ROOT / "backend" / "content" / "slides.py").read_text(encoding="utf-8")
    for banned in ("register_learning_media", "catalog.json", "media-explainers", "video-generation-model"):
        assert banned not in source, banned
    assert slides.KIND == "narrated-slides"


@pytest.mark.skipif(not REAL, reason="needs macOS say plus ffmpeg and ffprobe on PATH; this host has none")
def test_real_ffmpeg_narrated_slides_on_a_mac(data, tmp_path):
    spec = {"kind": KIND, "course_id": "python", "language": "en", "voice": "Samantha", "engine": "macos-say",
            "rate": 165, "tail_silence": 0.3, "slides": [{"id": "s1", "narration": "Hello.", "color": "#123456"}]}
    roles = NarratedSlides().render(spec, tmp_path / "real")
    assert (tmp_path / "real" / roles["video"]).stat().st_size > 1000


def test_a_slide_is_still_unless_the_owner_turns_motion_on(data, mac):
    """VIDEO_MODEL_ONLY.md bans "slideshows or camera motion over a still image" as a substitute for
    scene animation, so this backend must never move a slide on its own initiative. The default is a
    fitted still -- exactly the frame it always produced -- and `slides.motion` is the single place
    the owner can say otherwise. The manifest records which one was used, so a finished artifact never
    claims more than it is."""
    path = config.config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    def render():
        run = fakes.FakeRun()
        registry.use({"narration": Narration(run=run), "narrated-slides": NarratedSlides(run=run)})
        script = api.save_script("computer-vision", "slides", deck())
        job = api.request("computer-vision", script["script_id"], "narrated-slides")
        assert job["status"] == "completed", job
        folder = data / "content" / "computer-vision" / job["job_id"]
        clip = [c for c in run.calls if "-loop" in c][0]
        return clip[clip.index("-vf") + 1], json.loads((folder / "slides.json").read_text(encoding="utf-8"))

    view, manifest = render()
    assert "zoompan" not in view and "pad=" in view, view
    assert manifest["motion"] == "still"
    assert manifest["generated_video"] is False

    path.write_text(json.dumps({"slides": {"motion": True}}), encoding="utf-8")
    view, manifest = render()
    assert "zoompan" in view, view
    assert manifest["motion"] == "slow push-in per slide"
    assert manifest["generated_video"] is False, "moving a slide still does not make it generated video"


def test_motion_must_be_a_real_boolean(data):
    """This knob records a policy decision, so a truthy typo must not switch the route on."""
    path = config.config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"slides": {"motion": "yes please"}}), encoding="utf-8")
    with pytest.raises(ContentError):
        config.load()


def test_every_slide_encode_replaces_its_target(data, mac):
    """ffmpeg's `-n` refuses to overwrite and still exits 0 (measured on this host), so a clip left
    in the job folder by an earlier attempt would be handed back as this render's video and the
    probe would measure it happily. Every encode here must replace, not re-use."""
    run = fakes.FakeRun()
    registry.use({"narration": Narration(run=run), "narrated-slides": NarratedSlides(run=run)})
    script = api.save_script("computer-vision", "slides", deck())
    job = api.request("computer-vision", script["script_id"], "narrated-slides")
    assert job["status"] == "completed", job
    # This backend's own encodes: the per-slide clips and the concat, both writing an .mp4. The
    # narration backend's own ffmpeg muxes (writing .wav) are its business, not this test's.
    encodes = [call for call in run.calls
               if str(call[0]).endswith("ffmpeg") and str(call[-1]).endswith(".mp4")]
    assert encodes, run.calls
    for call in encodes:
        assert "-y" in call and "-n" not in call, call
