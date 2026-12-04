"""CLI and panel share Radar state and Ego handoff receipts."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from unittest import mock

APP = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("radar_cli_fixture", APP / "skills/ai-radar/scripts/personal_crew_radar.py")
CLI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLI)


def invoke(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = CLI.main(list(args))
    return code, json.loads(out.getvalue() or err.getvalue())


def test_local_controls_and_handoff_share_radar_records():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)):
        channel = "UC" + "A" * 22
        code, result = invoke("youtube-track", channel, "--name", "Example")
        assert code == 0 and result["tracked"] is True
        assert invoke("youtube-group", channel, "AI")[0] == 0
        assert invoke("youtube-mute", "video", "abcdefghijk", "--reason", "Not relevant")[0] == 0
        assert invoke("youtube-unmute", "video", "abcdefghijk")[0] == 0
        assert invoke("youtube-filter", "AI", "local AI", "--type", "channel")[0] == 0
        receipt = {"mode": "awaiting_user", "target": "https://www.youtube.com/@example/videos",
                   "proposed": {"channel": "@example"}, "handed_off": True}
        with mock.patch.object(CLI.youtube_ego, "run", return_value=receipt) as run:
            code, result = invoke("youtube", "subscribe", "--args", '{"channel":"@example"}', "--open")
        assert code == 0 and result["review_status"] == "pending"
        assert run.call_args.kwargs["apply"] is True
        assert invoke("youtube-review", result["review_id"], "owner_reported")[0] == 0
        stored = CLI.Radar(Path(tmp))._read()["youtube"]
        assert stored["account_actions"][0]["status"] == "owner_reported"
        assert stored["tracked"][channel]["group"] == "AI"


def test_youtube_read_is_preview_by_default():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)), \
            mock.patch.object(CLI.youtube_ego, "run", return_value={"mode": "read", "results": []}) as run:
        code, result = invoke("youtube", "search", "--args", '{"query":"AI"}')
        assert code == 0 and result["mode"] == "read"
        assert run.call_args.kwargs["apply"] is False


def test_youtube_cli_reads_requested_channel_tab():
    receipt = {"ok": True, "summary": "Visible page", "youtube_rows": [
        {"kind": "video", "title": "Short", "url": "https://www.youtube.com/shorts/abcdefghijk"}]}
    with mock.patch.object(CLI, "app_root", return_value=APP), \
            mock.patch.object(CLI.youtube_ego, "_run_laya", return_value=receipt) as run:
        code, result = invoke("youtube", "channel_videos", "--args", '{"target":"@example","tab":"shorts"}')
    assert code == 0 and result["source_tab"] == "shorts"
    assert result["results"][0]["id"] == "abcdefghijk"
    assert run.call_args.args[1].endswith("/@example/shorts")


def test_visible_transcript_read_save_is_review_only_and_fails_closed():
    receipt = {"ok": True, "verified": True, "video_id": "abcdefghijk", "complete": False,
               "segments": [{"start_ms": 1500, "text": "Visible test segment"}]}
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)), \
            mock.patch.object(CLI.youtube_ego, "run", return_value=receipt) as read:
        code, result = invoke("transcript-read-save", "abcdefghijk")
        assert code == 0 and result["provenance"] == "youtube_visible_review"
        assert result["language"] == "und" and result["language_source"] == "unknown"
        assert result["source_coverage"] == "partial" and result["scheduled_processing"] == "excluded"
        assert read.call_args.args[:2] == ("transcript", {"video_id": "abcdefghijk"})
        assert invoke("transcript-search", "abcdefghijk", "visible", "--language", "und")[1]["matches"][0]["start_ms"] == 1500
        read.return_value = {**receipt, "video_id": "lmnopqrstuv"}
        code, result = invoke("transcript-read-save", "abcdefghijk", "--replace")
        assert code == 1 and result["error"] == "ego_transcript_unverified"
        assert CLI.Radar(Path(tmp)).transcript("abcdefghijk", "und")["segments"] == receipt["segments"]


def test_timestamped_text_import_is_searchable_and_idempotent():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)):
        text = Path(tmp) / "transcript.txt"
        text.write_text("0:00\nIntro line\ncontinued here\n[1:05] Evaluation follows\n", encoding="utf-8")
        args = ("transcript-import-text", str(text), "--video-id", "abcdefghijk", "--language", "en", "--provenance", "user_supplied")
        code, first = invoke(*args)
        assert code == 0 and first["segment_count"] == 2
        assert invoke(*args)[1]["unchanged"] is True
        code, result = invoke("transcript-search", "abcdefghijk", "evaluation", "--language", "en")
        assert code == 0 and result["matches"][0]["time"] == "00:01:05"
        saved = CLI.Radar(Path(tmp)).transcript("abcdefghijk", "en")
        assert saved["segments"][0]["text"] == "Intro line continued here"


def test_timestamped_import_rejects_missing_times_invalid_times_and_symlinks():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)):
        text = Path(tmp) / "transcript.txt"
        args = ("transcript-import-text", str(text), "--video-id", "abcdefghijk", "--language", "en", "--provenance", "authorized")
        for content in ("No timestamp here", "1:99 Invalid time", "0:00\n1:00 Second line"):
            text.write_text(content, encoding="utf-8")
            code, result = invoke(*args)
            assert code == 1 and result["error"] == "bad_transcript"
        text.write_text("0:00 Hello", encoding="utf-8")
        link = Path(tmp) / "link.txt"
        link.symlink_to(text)
        code, result = invoke("transcript-import-text", str(link), *args[2:])
        assert code != 0 and result["ok"] is False


def test_caption_import_preserves_timing_and_searches_both_formats():
    samples = (
        "WEBVTT\n\nNOTE source supplied by owner\n\nfirst-cue\n00:00:01.250 --> 00:00:02.500 align:start\n<v Alice>Hello &amp; welcome</v>\n\n00:03.000 --> 00:04.000\nSecond line\n",
        "1\n00:00:01,250 --> 00:00:02,500\nHello &amp; welcome\n\n2\n00:00:03,000 --> 00:00:04,000\nSecond line\n",
    )
    for sample in samples:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)):
            path = Path(tmp) / "captions.txt"
            path.write_text(sample, encoding="utf-8")
            args = ("transcript-import-text", str(path), "--video-id", "abcdefghijk", "--language", "en", "--provenance", "user_supplied")
            code, result = invoke(*args)
            assert code == 0 and result["segment_count"] == 2
            hit = invoke("transcript-search", "abcdefghijk", "hello")[1]["matches"][0]
            assert hit["start_ms"] == 1250 and hit["text"] == "Hello & welcome"
            assert invoke(*args)[1]["unchanged"] is True


def test_caption_import_rejects_bad_cues_and_accepts_longer_transcripts():
    for value in ("WEBVTT\n\n00:99.000 --> 01:00.000\nBad", "WEBVTT\n\n00:01.000 --> 00:00.000\nBad", "WEBVTT\n\n00:01.000 --> 00:02.000\n"):
        with __import__("pytest").raises(Exception) as exc:
            CLI.parse_timestamped_transcript(value)
        assert getattr(exc.value, "code", None) == "bad_transcript"
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)):
        path = Path(tmp) / "long.txt"
        path.write_text("\n".join(f"{i // 60:02}:{i % 60:02} Line {i}" for i in range(750)), encoding="utf-8")
        code, result = invoke("transcript-import-text", str(path), "--video-id", "abcdefghijk", "--language", "en", "--provenance", "user_supplied")
        assert code == 0 and result["segment_count"] == 750


def test_transcript_read_uses_laya_and_returns_partial_segments_without_saving():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(CLI, "app_root", return_value=Path(tmp)):
        receipt = {"ok": True, "verified": True, "video_id": "abcdefghijk", "url": "https://www.youtube.com/watch?v=abcdefghijk",
                   "segments": [{"start_ms": 1000, "text": "Visible segment"}]}
        urls = type("Urls", (), {"yt_watch": staticmethod(lambda video_id, t=None: "https://www.youtube.com/watch?v=" + video_id)})
        with mock.patch.object(CLI.youtube_ego, "_builder", return_value=urls), \
                mock.patch.object(CLI.youtube_ego, "_run_laya", return_value=receipt) as run:
            code, result = invoke("youtube", "transcript", "--args", '{"video_id":"abcdefghijk"}')
        assert code == 0 and result["segments"] == receipt["segments"]
        assert result["language"] is None and result["complete"] is False
        assert run.call_args.kwargs["transcript"] is True
        assert CLI.Radar(Path(tmp)).transcript_index() == []


def test_subscription_preview_exposes_observed_button_without_claiming_account_state():
    receipt = {"ok": True, "verified": True, "route": {"site_pack": "youtube"}, "summary": "",
               "youtube_rows": [], "youtube_subscription_control": "Subscribed"}
    with mock.patch.object(CLI, "app_root", return_value=APP), \
            mock.patch.object(CLI.youtube_ego, "_run_laya", return_value=receipt):
        code, result = invoke("youtube", "subscribe", "--args", '{"channel":"@example"}')
    assert code == 0 and result["current"]["subscription_button"] == "Subscribed"
    assert result["current"]["account"] == "confirm in Ego Lite"
    receipt["youtube_subscription_control"] = "Untrusted custom label"
    with mock.patch.object(CLI, "app_root", return_value=APP), \
            mock.patch.object(CLI.youtube_ego, "_run_laya", return_value=receipt):
        assert invoke("youtube", "unsubscribe", "--args", '{"channel":"@example"}')[1]["current"]["subscription_button"] is None
