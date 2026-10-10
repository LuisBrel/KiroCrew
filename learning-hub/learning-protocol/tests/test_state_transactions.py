from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import state_store  # noqa: E402
from state_store import StateStore, StateStoreError  # noqa: E402


class _OsWithout:
    """The os module minus one name: Windows Pythons before 3.13 have no os.fchmod."""

    def __init__(self, missing: str) -> None:
        self._missing = missing

    def __getattr__(self, name: str):
        if name == self._missing:
            raise AttributeError(f"module 'os' has no attribute {name!r}")
        return getattr(os, name)


class AtomicWriteTests(unittest.TestCase):
    def test_atomic_write_works_where_os_has_no_fchmod(self) -> None:
        # The locked toolchain is CPython 3.12 on Windows, where os.fchmod does not exist.
        with tempfile.TemporaryDirectory() as td, patch.object(state_store, "os", _OsWithout("fchmod")):
            target = Path(td) / "CURRENT.json"
            state_store.atomic_write_json(target, {"revision": 1})
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"revision": 1})
            self.assertEqual(sorted(p.name for p in Path(td).iterdir()), ["CURRENT.json"])

    def test_a_failed_write_closes_and_removes_its_temporary_file(self) -> None:
        # A failure must surface as itself and leave no temporary file. On Windows an
        # open file cannot be unlinked, so a leaked descriptor turned this into WinError 32.
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "CURRENT.json"
            with patch.object(os, "fchmod", side_effect=OSError("chmod refused"), create=True):
                with self.assertRaisesRegex(OSError, "chmod refused"):
                    state_store.atomic_write_json(target, {"revision": 1})
            self.assertEqual(list(Path(td).iterdir()), [])


class StateTransactionTests(unittest.TestCase):
    def test_commit_preserves_old_object_and_moves_one_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StateStore(td)
            initial, domains = store.read_snapshot()
            old_hash = initial["objects"]["progress"]
            progress = dict(domains["progress"])
            progress["exact_next_action"] = "Complete the retrieval exercise."
            updated = store.commit({"progress": progress}, expected_revision=0, metadata={"test": True})

            self.assertEqual(updated["revision"], 1)
            self.assertNotEqual(updated["objects"]["progress"], old_hash)
            self.assertEqual(store.get_object(old_hash), domains["progress"])
            self.assertTrue(store.verify()["ok"])

    def test_stale_revision_fails_without_pointer_change(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StateStore(td)
            initial, domains = store.read_snapshot()
            store.commit({"reviews": {"schema_version": "1.0", "items": []}}, expected_revision=0)
            before = store.read_current()
            with self.assertRaises(StateStoreError):
                store.commit({"progress": domains["progress"]}, expected_revision=initial["revision"])
            self.assertEqual(store.read_current(), before)

    def test_paths_cannot_escape_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StateStore(td)
            with self.assertRaises(StateStoreError):
                from state_store import bounded_path
                bounded_path(store.workspace, "../escape.json")

    def test_changed_domains_names_only_content_that_actually_changed(self) -> None:
        """A whole-snapshot commit must not claim every domain changed.

        ``learning_hub._change`` passes the entire snapshot, so the old
        ``sorted(updates)`` labelled all six domains as changed even for a no-op
        commit. Observed live on the installed Learning app: a transaction whose
        before/after hashes were identical for all six domains still listed all six.
        The audit field has to mean what it says; the hashes stay authoritative.
        """
        import json
        with tempfile.TemporaryDirectory() as td:
            store = StateStore(td)
            current, domains = store.read_snapshot()

            def transaction_of(state):
                path = store.record_path("transactions", state["last_transaction_id"])
                return json.loads(Path(path).read_text())

            # Whole snapshot, nothing changed -> no domain may be reported.
            same = store.commit(dict(domains), expected_revision=current["revision"], metadata={"test": True})
            self.assertEqual(transaction_of(same)["changed_domains"], [])

            # Whole snapshot with one real edit -> exactly that domain.
            domains["progress"]["exact_next_action"] = "Explain the reciprocal without a hint."
            edited = store.commit(dict(domains), expected_revision=same["revision"], metadata={"test": True})
            self.assertEqual(transaction_of(edited)["changed_domains"], ["progress"])

            # A selective commit of unchanged content is a no-op in content terms...
            reviews = {"schema_version": "1.0", "items": []}
            noop = store.commit({"reviews": reviews}, expected_revision=edited["revision"])
            self.assertEqual(transaction_of(noop)["changed_domains"], [])

            # ...and a selective commit keeps naming just the domain it changed.
            reviews = {"schema_version": "1.0", "items": [{"id": "r1", "decision": "pending"}]}
            selective = store.commit({"reviews": reviews}, expected_revision=noop["revision"])
            self.assertEqual(transaction_of(selective)["changed_domains"], ["reviews"])


if __name__ == "__main__":
    unittest.main()
