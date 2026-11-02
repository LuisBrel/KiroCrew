"""Course-linked Library imports stay inside the host upload and app data roots."""
import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import library  # noqa: E402
import study_timer  # noqa: E402

COURSE = "statistics"


@pytest.fixture
def stores(monkeypatch, tmp_path):
    data = tmp_path / "app-data"
    crew = tmp_path / "crew"
    uploads = crew / "uploads"
    uploads.mkdir(parents=True)
    monkeypatch.setattr(study_timer, "_app_data", lambda: data)
    monkeypatch.setattr(library, "_data_home", lambda: crew)
    return uploads


def upload(uploads, name="lecture.mp3", content=b"ID3\x04\x00\x00\x00\x00\x00\x00"):
    path = uploads / f"{'a' * 32}_{name}"
    path.write_bytes(content)
    return path


def test_import_copies_into_app_data_and_lists_the_course_link(stores):
    source = upload(stores)
    out = library.import_file(COURSE, {
        "upload_path": str(source), "scope": "section:s-1-1", "title": "Lecture recording",
    })
    row = out["resource"]
    assert out["status"] == "added"
    assert row["title"] == "Lecture recording"
    assert row["scope"] == "section:s-1-1"
    assert row["kind"] == "audio"
    assert row["filename"] == "lecture.mp3"
    copied = library._course_root(COURSE) / row["resource_id"] / "lecture.mp3"
    assert copied.read_bytes() == source.read_bytes()
    listed = library.list_resources(COURSE)
    assert [item["resource_id"] for item in listed["resources"]] == [row["resource_id"]]
    served = library.serve_file(COURSE, row["resource_id"])
    try:
        assert served.content_type == "audio/mpeg"
        assert served.body() == source.read_bytes()
    finally:
        served.close()


def test_duplicate_bytes_and_scope_reuse_the_existing_resource(stores):
    source = upload(stores)
    payload = {"upload_path": str(source), "scope": "unit:u1", "title": "Lecture"}
    first = library.import_file(COURSE, payload)
    second = library.import_file(COURSE, {**payload, "title": "Same lecture"})
    assert second["status"] == "already-imported"
    assert second["resource"]["resource_id"] == first["resource"]["resource_id"]
    assert len(library.list_resources(COURSE)["resources"]) == 1


def test_only_regular_files_inside_the_host_upload_root_are_accepted(stores, tmp_path):
    outside = tmp_path / "outside.mp3"
    outside.write_bytes(b"ID3outside")
    with pytest.raises(ValueError, match="uploader"):
        library.import_file(COURSE, {
            "upload_path": str(outside), "scope": "course", "title": "Outside",
        })
    target = upload(stores, "linked.mp3")
    link = stores / ("b" * 32 + "_linked.mp3")
    link.symlink_to(target)
    with pytest.raises(ValueError, match="unavailable"):
        library.import_file(COURSE, {
            "upload_path": str(link), "scope": "course", "title": "Linked",
        })


def test_empty_unsupported_and_oversize_files_are_refused(stores, monkeypatch):
    empty = stores / ("c" * 32 + "_empty.mp3")
    empty.write_bytes(b"")
    with pytest.raises(ValueError, match="empty"):
        library.import_file(COURSE, {
            "upload_path": str(empty), "scope": "course", "title": "Empty",
        })
    unsupported = upload(stores, "notes.exe", b"MZpayload")
    with pytest.raises(ValueError, match="Unsupported"):
        library.import_file(COURSE, {
            "upload_path": str(unsupported), "scope": "course", "title": "Program",
        })
    monkeypatch.setattr(library, "MAX_FILE", 3)
    too_large = upload(stores, "large.txt", b"four")
    with pytest.raises(ValueError, match="too large"):
        library.import_file(COURSE, {
            "upload_path": str(too_large), "scope": "course", "title": "Large",
        })


def test_delete_is_recoverable_and_removes_the_catalogue_row(stores):
    row = library.import_file(COURSE, {
        "upload_path": str(upload(stores)), "scope": "course", "title": "Lecture",
    })["resource"]
    out = library.delete_resource(COURSE, row["resource_id"])
    assert out["status"] == "removed" and out["recoverable"] is True
    assert library.list_resources(COURSE)["resources"] == []
    trash = library._course_root(COURSE) / ".trash"
    assert any(path.is_dir() and path.name.endswith(row["resource_id"]) for path in trash.iterdir())


def test_dispatch_pins_the_import_shape(stores):
    path = upload(stores)
    with pytest.raises(ValueError, match="needs upload_path"):
        library.dispatch("POST", ["courses", COURSE, "library-resources"], {
            "upload_path": str(path), "scope": "course", "title": "Lecture", "path": "/etc/passwd",
        })
    out = library.dispatch("POST", ["courses", COURSE, "library-resources"], {
        "upload_path": str(path), "scope": "course", "title": "Lecture",
    })
    assert out["status"] == "added"
