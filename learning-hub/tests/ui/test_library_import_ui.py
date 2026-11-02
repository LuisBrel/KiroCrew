"""Course-linked Library imports: picker, grouped scope, persistence and all file players."""
from __future__ import annotations

import json


FIXTURES = {"fixtures": ["shell", "practice"]}


def boot(harness, *, practice=None, upload_path="/uploads/0123456789abcdef0123456789abcdef_lecture-notes.pdf"):
    h = harness(viewport=(1280, 1000))
    h.page.add_init_script("window.__lhPractice = " + json.dumps(practice or {}) + ";")
    h.page.add_init_script(
        "window.__lhUploadFile = async file => " + json.dumps(upload_path) + ";"
    )
    page = h.open(FIXTURES, "#/math-analysis/unit-1/sec-1-3/library")
    page.wait_for_selector('#lh-panel-library[data-state="ready"]')
    return h, page


def test_add_content_uploads_then_links_a_file_to_a_section(harness, tmp_path, shots_dir):
    h, page = boot(harness)
    chosen = tmp_path / "lecture-notes.pdf"
    chosen.write_bytes(b"%PDF-1.7\nfixture")

    page.get_by_role("button", name="Add content", exact=True).first.click()
    dialog = page.locator("dialog.lh-import-dialog[open]")
    dialog.wait_for()
    assert dialog.get_by_role("heading", name="Add content to the Library").is_visible()
    dialog.locator('input[type="file"]').set_input_files(str(chosen))
    dialog.locator('input[type="text"]').fill("Vision measurement notes")

    dialog.locator('[data-part="library-import-scope"]').click()
    groups = dialog.locator(".lh-select-group-title").all_text_contents()
    assert groups[:2] == ["Course", "Unit 1: Sequences and series"]
    dialog.locator('.lh-select-option[data-value="section:s-1-3"]').click()
    dialog.screenshot(path=str(shots_dir / "library-add-material.png"))
    dialog.get_by_role("button", name="Add to Library").click()

    dialog.wait_for(state="detached")
    row = page.locator('[data-scope="section:s-1-3"] li[data-item]', has_text="Vision measurement notes")
    row.wait_for()
    assert row.get_by_role("link", name="Open document").is_visible()
    assert row.get_by_role("link", name="Download").is_visible()
    assert row.get_by_text("Imported document").is_visible()
    page.locator('#lh-panel-library').screenshot(path=str(shots_dir / "library-linked-resource.png"))
    failures = [
        error for error in h.app_errors()
        if not (str(error.get("url", "")).startswith("file:")
                and ("Failed to load resource" in str(error.get("text", "")) or error.get("failed")))
    ]
    assert failures == [] and h.non_file_requests() == []


def test_imported_audio_video_image_and_documents_render_their_own_controls(harness):
    resources = [
        {"resource_id": "lr-" + "1" * 20, "course_id": "math-analysis", "title": "Section audio",
         "scope": "section:s-1-3", "kind": "audio", "mime": "audio/mpeg", "filename": "audio.mp3",
         "original_name": "audio.mp3", "bytes": 2048, "sha256": "1" * 64, "created_at": "2026-10-01T10:00:00Z"},
        {"resource_id": "lr-" + "2" * 20, "course_id": "math-analysis", "title": "Section video",
         "scope": "section:s-1-3", "kind": "video", "mime": "video/mp4", "filename": "video.mp4",
         "original_name": "video.mp4", "bytes": 4096, "sha256": "2" * 64, "created_at": "2026-10-01T10:00:00Z"},
        {"resource_id": "lr-" + "3" * 20, "course_id": "math-analysis", "title": "Section diagram",
         "scope": "unit:u1", "kind": "image", "mime": "image/png", "filename": "diagram.png",
         "original_name": "diagram.png", "bytes": 1024, "sha256": "3" * 64, "created_at": "2026-10-01T10:00:00Z"},
        {"resource_id": "lr-" + "4" * 20, "course_id": "math-analysis", "title": "Course handout",
         "scope": "course", "kind": "document", "mime": "application/pdf", "filename": "handout.pdf",
         "original_name": "handout.pdf", "bytes": 8192, "sha256": "4" * 64, "created_at": "2026-10-01T10:00:00Z"},
    ]
    h, page = boot(harness, practice={"libraryResources": resources})
    section = page.locator('[data-scope="section:s-1-3"]')
    unit = page.locator('[data-scope="unit:u1"]')
    course = page.locator('[data-scope="course"]')
    assert section.locator('audio[aria-label="Section audio"]').count() == 1
    assert section.locator('video[aria-label="Section video"]').count() == 1
    assert unit.locator('img[alt="Section diagram"]').count() == 1
    assert course.get_by_role("link", name="Open document").is_visible()
    failures = [
        error for error in h.app_errors()
        if not (str(error.get("url", "")).startswith("file:")
                and ("Failed to load resource" in str(error.get("text", "")) or error.get("failed")))
    ]
    assert failures == [] and h.non_file_requests() == []
