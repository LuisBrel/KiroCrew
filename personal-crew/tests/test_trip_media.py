"""Images need a licence, and retention is a report, never a deletion."""

from __future__ import annotations

import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import media, paths  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


class LicenceTests(unittest.TestCase):
    def test_an_unknown_licence_is_refused(self) -> None:
        with self.assertRaises(media.LicenceError):
            media.record(SLUG, "x.png", licence="probably-fine", source_url="https://example.org")

    def test_an_image_needs_the_page_it_came_from(self) -> None:
        with self.assertRaises(media.LicenceError):
            media.record(SLUG, "x.png", licence="CC0", source_url="")

    def test_an_attribution_licence_needs_an_author(self) -> None:
        with self.assertRaises(media.LicenceError):
            media.record(SLUG, "x.png", licence="CC-BY", source_url="https://example.org")
        entry = media.record(SLUG, "x.png", licence="CC-BY", source_url="https://example.org", author="A. Photographer")
        self.assertEqual(entry["licence"], "CC-BY")

    def test_public_domain_needs_no_author(self) -> None:
        self.assertEqual(
            media.record(SLUG, "x.png", licence="public-domain", source_url="https://example.org")["author"], None
        )


class ImageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.media_dir = self.root / "data" / "trips" / SLUG / "media"
        self.media_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_an_unlicensed_file_is_never_embedded(self) -> None:
        (self.media_dir / "mystery.png").write_bytes(PNG)
        self.assertEqual(media.licensed_images(self.root / "data", SLUG), {})
        from render_trip_artifact import render

        result = render(SLUG, edition="full", _approval_verified=True)
        self.assertEqual(result["images"], 0)
        html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")
        self.assertNotIn("base64", html)

    def test_a_licensed_image_is_embedded_inline_with_its_credit(self) -> None:
        (self.media_dir / "view.png").write_bytes(PNG)
        entry = media.record(SLUG, "view.png", licence="CC-BY", source_url="https://commons.example/view",
                             author="A. Photographer", title="The view")
        media.append(self.root / "data", SLUG, entry)

        from render_trip_artifact import render

        result = render(SLUG, edition="full", _approval_verified=True)
        self.assertEqual(result["images"], 1)
        html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("CC-BY", html)
        self.assertIn("A. Photographer", html)
        self.assertIn("https://commons.example/view", html)
        self.assertNotIn('src="https://', html)   # the image is inline, not fetched at read time

    def test_a_record_for_a_missing_file_is_ignored(self) -> None:
        media.append(self.root / "data", SLUG,
                     media.record(SLUG, "gone.png", licence="CC0", source_url="https://example.org/gone"))
        self.assertEqual(media.licensed_images(self.root / "data", SLUG), {})


class AdmitTests(unittest.TestCase):
    """`media` used to answer `recorded` for a file that was not there.

    A record is a promise that the artifact can inline the image, so the file has to be
    real, small enough to inline, and inside the trip's own media folder.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.data = self.root / "data"
        self.media_dir = self.root / "data" / "trips" / SLUG / "media"
        self.media_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _outside(self, name: str = "photo.png", body: bytes = PNG) -> Path:
        path = self.root / "downloads" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return path

    def test_a_file_that_is_not_there_is_refused(self) -> None:
        with self.assertRaises(media.LicenceError) as caught:
            media.admit(self.data, SLUG, str(self.root / "downloads" / "never-saved.png"))
        self.assertIn("no such image file", str(caught.exception))

    def test_a_file_from_outside_media_is_copied_in_and_named_by_its_basename(self) -> None:
        name = media.admit(self.data, SLUG, str(self._outside()))
        self.assertEqual(name, "photo.png")
        self.assertTrue((self.media_dir / "photo.png").is_file())

    def test_the_same_image_keeps_exactly_one_record(self) -> None:
        path = self._outside()
        media.record_image(self.data, SLUG, str(path), licence="CC-BY-SA",
                           source_url="https://commons.example/view", author="A. Photographer")
        media.record_image(self.data, SLUG, str(path), licence="CC0", source_url="https://commons.example/view")
        rows = media.load(self.data, SLUG)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["licence"], "CC0")
        self.assertEqual(rows[0]["file"], "photo.png")
        self.assertFalse(Path(rows[0]["file"]).is_absolute(), "a record holds a name, never a host path")

    def test_a_slug_that_climbs_out_of_the_data_root_is_refused(self) -> None:
        """`media` built its own path, so it skipped the slug guard every other file uses."""
        for slug in ("../../escaped", "a/b", ".hidden"):
            with self.subTest(slug=slug):
                with self.assertRaises(ValueError):
                    media.append(self.data, slug, {"file": "x.png"})
        self.assertFalse((self.root / "escaped").exists())

    def test_a_same_named_file_with_different_bytes_is_refused(self) -> None:
        media.record_image(self.data, SLUG, str(self._outside()), licence="CC0",
                           source_url="https://commons.example/view")
        other = self._outside(body=PNG + b"\x00")
        with self.assertRaises(media.LicenceError) as caught:
            media.admit(self.data, SLUG, str(other))
        self.assertIn("different content", str(caught.exception))

    def test_an_image_too_large_to_inline_is_refused(self) -> None:
        big = self._outside(name="huge.png", body=b"0" * (media.MAX_IMAGE_BYTES + 1))
        with self.assertRaises(media.LicenceError) as caught:
            media.admit(self.data, SLUG, str(big))
        self.assertIn("over the", str(caught.exception))
        self.assertFalse((self.media_dir / "huge.png").exists())

    def test_the_recorded_image_reaches_the_page_with_its_credit(self) -> None:
        import os
        import subprocess

        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.data), "PYTHONDONTWRITEBYTECODE": "1"}
        recorded = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "media", SLUG, "--file", str(self._outside()),
             "--licence", "CC-BY-SA", "--source-url", "https://commons.example/view",
             "--author", "A. Photographer", "--title", "The view"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stdout + recorded.stderr)
        from render_trip_artifact import render

        result = render(SLUG, edition="full", _approval_verified=True)
        self.assertEqual(result["images"], 1)
        html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")
        for phrase in ("data:image/png;base64,", "CC-BY-SA", "A. Photographer", "https://commons.example/view"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, html)


class RetentionTests(unittest.TestCase):
    def test_the_report_names_what_exceeds_the_window_and_never_deletes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            trips = root / "data" / "trips"
            for index in range(4):
                (trips / f"trip-{index}" / "media").mkdir(parents=True)
                (trips / f"trip-{index}" / "media" / "big.bin").write_bytes(b"x" * 64)
            report = media.retention_report(root / "data", keep_trips=2, media_cap_bytes=32)
            self.assertEqual(report["trips"], 4)
            self.assertEqual(len(report["beyond_keep"]), 2)
            self.assertEqual(len(report["over_media_cap"]), 4)
            self.assertIn("nothing here is deleted", report["note"])
            self.assertTrue((trips / "trip-0").is_dir(), "the report must not remove anything")
            self.assertEqual(len(list(trips.iterdir())), 4)

    def test_an_empty_data_root_is_not_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = media.retention_report(Path(tmp) / "data")
            self.assertEqual(report["trips"], 0)
            self.assertEqual(report["beyond_keep"], [])

    def test_the_cli_reports_without_touching_the_tree(self) -> None:
        import os
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "trip.py"), "retention", "--keep", "0"],
                capture_output=True, text=True, env=env, cwd=str(APP),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["trips"], 1)
            self.assertTrue((root / "data" / "trips" / SLUG).is_dir())


if __name__ == "__main__":
    unittest.main(verbosity=2)
