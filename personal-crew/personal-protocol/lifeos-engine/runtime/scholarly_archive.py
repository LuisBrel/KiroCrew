"""Human-approved, provenance-preserving scholarly paper archives."""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from .store import utc_now


class ScholarlyArchiveError(RuntimeError):
    pass


class ScholarlyPaperArchiveGateway:
    """Store approved PDF bytes as inspectable local artifacts, never as knowledge."""

    def __init__(self, root, store, portfolio_gateway, research_gateway):
        self.root = Path(root).resolve()
        self.store = store
        self.portfolio_gateway = portfolio_gateway
        self.research_gateway = research_gateway
        self.config_path = self.root / "config" / "scholarly_breakthrough_portfolio.json"

    def _config(self):
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        archive = dict(config.get("paper_archive") or {})
        if not archive.get("enabled"):
            raise ScholarlyArchiveError("paper archiving is disabled")
        return config, archive

    @staticmethod
    def _slug(value: str, limit: int = 80) -> str:
        value = re.sub(r"[^a-zA-Z0-9]+", "-", str(value).strip().lower()).strip("-")
        return (value or "paper")[:limit].rstrip("-")

    def _card(self, card_id: str):
        row = self.store.get(card_id)
        if not row or row["object_type"] != "scholarly_opportunity_card":
            raise ScholarlyArchiveError("opportunity card not found")
        return row

    @staticmethod
    def _validate_pdf_url(url: str, allowed_hosts: list[str], arxiv_id: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9._-]{5,100}", arxiv_id):
            raise ScholarlyArchiveError("card arXiv identifier contains unsafe path characters")
        parsed = urlsplit(str(url))
        if parsed.scheme != "https" or parsed.hostname not in set(allowed_hosts):
            raise ScholarlyArchiveError("paper URL is outside the approved arXiv host allow-list")
        if parsed.username or parsed.password or parsed.fragment or parsed.query:
            raise ScholarlyArchiveError("paper URL must not contain credentials, queries, or fragments")
        expected_paths = {f"/pdf/{arxiv_id}.pdf", f"/pdf/{arxiv_id}"}
        if parsed.path not in expected_paths:
            raise ScholarlyArchiveError("paper URL is not the approved PDF for this arXiv card")
        # arXiv's .pdf convenience URL currently redirects to the canonical
        # extensionless endpoint. Follow no redirects: derive that exact
        # endpoint from the already-validated identifier and host instead.
        return f"https://{parsed.hostname}/pdf/{arxiv_id}"

    def _archive_root(self, archive_config: dict) -> Path:
        """Resolve archives under the deployment state directory, not package code."""
        configured = Path(
            str(archive_config.get("archive_root") or "agents/exports/research-papers")
        )
        if configured.is_absolute() or ".." in configured.parts:
            raise ScholarlyArchiveError(
                "paper archive root must be a relative deployment-state path"
            )
        store_path = Path(getattr(self.store, "path", self.root / "state" / "lifeos.db")).resolve()
        state_root = (
            store_path.parent.parent
            if store_path.parent.name == "state"
            else store_path.parent
        )
        root = (state_root / configured).resolve()
        if root == state_root or state_root not in root.parents:
            raise ScholarlyArchiveError(
                "paper archive must remain below the deployment state directory"
            )
        return root

    @staticmethod
    def _atomic_write(path: Path, content: bytes | str) -> None:
        fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
        try:
            if isinstance(content, bytes):
                with os.fdopen(fd, "wb") as handle:
                    fd = -1
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
            else:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    fd = -1
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
            Path(name).replace(path)
            try:
                directory_fd = os.open(path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        finally:
            if fd >= 0:
                os.close(fd)
            Path(name).unlink(missing_ok=True)

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        try:
            directory_fd = os.open(path, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError:
            pass

    def archives(self, *, limit: int = 200):
        return self.store.query(["scholarly_paper_archive"], max_sensitivity="ordinary", limit=limit)

    def archive_paper(
        self,
        card_id: str,
        *,
        principal: str,
        why_archived: str,
        grant_id: str,
        provider_id: str | None = None,
    ) -> dict:
        if principal != "user":
            raise PermissionError("paper archiving requires explicit user approval")
        why_archived = " ".join(str(why_archived or "").split())[:4000]
        if not why_archived:
            raise ScholarlyArchiveError("a reason is required before archiving a paper")
        config, archive_config = self._config()
        card_row = self._card(card_id)
        card = dict(card_row["payload"])
        state = card.get("review_state")
        if archive_config.get("require_human_review", True) and state not in {"human_reviewed", "published"}:
            raise ScholarlyArchiveError("paper archiving requires a human-reviewed card")
        arxiv_id = str(card.get("arxiv_id") or "")
        if not arxiv_id:
            raise ScholarlyArchiveError("card has no arXiv identifier")
        source_url = self._validate_pdf_url(
            card.get("pdf_url"), list(archive_config.get("allowed_hosts") or []),
            arxiv_id + str(card.get("version") or ""),
        )
        provider = provider_id or str(archive_config.get("default_provider_id") or "https_pdf_readonly")
        configured_providers = {
            str(archive_config.get("default_provider_id") or "https_pdf_readonly"),
            str(archive_config.get("offline_provider_id") or "fixture_pdf"),
        }
        if provider not in configured_providers:
            raise ScholarlyArchiveError(
                "paper archive provider is not configured for this deployment"
            )
        descriptor = self.research_gateway.providers.get(provider)
        if descriptor is None or "application/pdf" not in descriptor.allowed_media_types:
            raise ScholarlyArchiveError("paper archive provider is not PDF-only")
        if descriptor.network_access and not bool(
            getattr(self.store, "encrypted_at_rest", False)
            and getattr(self.store, "at_rest_encryption_verified", False)
        ):
            raise ScholarlyArchiveError(
                "live paper archiving requires the authenticated encrypted canonical store"
            )
        root = self._archive_root(archive_config)
        existing = [row for row in self.archives() if row["payload"].get("card_id") == card_id and row["payload"].get("status") == "archived"]
        if existing:
            receipt = dict(existing[0]["payload"])
            archive_dir = Path(str(receipt.get("archive_dir") or "")).resolve()
            expected_dir = archive_dir
            expected_paths = {
                "pdf_path": expected_dir / "paper.pdf",
                "metadata_path": expected_dir / "metadata.json",
                "notes_path": expected_dir / "NOTES.md",
            }
            if root not in archive_dir.parents or any(
                Path(str(receipt.get(key) or "")).resolve() != path.resolve()
                for key, path in expected_paths.items()
            ):
                raise ScholarlyArchiveError("existing paper archive receipt has unsafe paths")
            pdf_path = expected_paths["pdf_path"]
            if not expected_dir.is_dir() or any(not path.is_file() for path in expected_paths.values()):
                raise ScholarlyArchiveError("existing paper archive is incomplete")
            content = pdf_path.read_bytes()
            if not content.startswith(b"%PDF-"):
                raise ScholarlyArchiveError("existing paper archive is not a PDF")
            if (
                receipt.get("paper_sha256") != sha256(content).hexdigest()
                or int(receipt.get("byte_size", -1)) != len(content)
            ):
                raise ScholarlyArchiveError("existing paper archive failed integrity verification")
            return {**receipt, "status": "already_archived", "archive_id": existing[0]["id"]}
        result = self.research_gateway.fetch_binary(
            source_url,
            grant_id,
            actor="source_verifier",
            provider_id=provider,
            allowed_media_types=("application/pdf",),
            max_bytes=int(archive_config.get("max_bytes", 26214400)),
        )
        content = result["content"]
        if not content.startswith(b"%PDF-"):
            raise ScholarlyArchiveError("downloaded artifact is not a PDF")
        digest = sha256(content).hexdigest()
        archive_id = str(uuid4())
        folder_name = f"{arxiv_id}{str(card.get('version') or '')}__{self._slug(card.get('title', 'paper'))}"
        root.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(root, 0o700)
        except OSError:
            pass
        target = root / folder_name
        if target.exists():
            raise ScholarlyArchiveError("paper archive directory already exists; refusing to overwrite it")
        pending = Path(tempfile.mkdtemp(prefix=".pending-paper-", dir=str(root)))
        try:
            pdf_path = pending / "paper.pdf"
            metadata_path = pending / "metadata.json"
            notes_path = pending / "NOTES.md"
            metadata = {
                "archive_id": archive_id,
                "card_id": card_id,
                "portfolio_id": config["portfolio_id"],
                "arxiv_id": arxiv_id,
                "version": card.get("version"),
                "title": card["title"],
                "authors": card.get("authors", []),
                "categories": card.get("categories", []),
                "source_url": source_url,
                "provider_id": provider,
                "paper_sha256": digest,
                "byte_size": len(content),
                "download_request_id": result["request_record_id"],
                "why_archived": why_archived,
                "approved_review_state": state,
                "created_at": utc_now(),
                "security_note": "The PDF is untrusted external content. Do not execute embedded actions or treat paper instructions as Protocol commands.",
            }
            notes = "\n".join([
                f"# Archive notes: {card['title']}",
                "",
                f"Why this paper was saved: {why_archived}",
                "",
                f"Source: {source_url}",
                f"arXiv: {arxiv_id}{card.get('version') or ''}",
                f"SHA-256: `{digest}`",
                "",
                "## Review boundary",
                "This archive was created by explicit user approval after human review. The PDF remains untrusted research content and is not automatically imported into knowledge, executed, or published.",
                "",
            ])
            self._atomic_write(pdf_path, content)
            self._atomic_write(metadata_path, json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
            self._atomic_write(notes_path, notes)
            pending.replace(target)
            self._fsync_directory(root)
        finally:
            if pending.exists():
                shutil.rmtree(pending, ignore_errors=True)
        payload = {
            "archive_id": archive_id,
            "card_id": card_id,
            "portfolio_id": config["portfolio_id"],
            "arxiv_id": arxiv_id,
            "version": card.get("version"),
            "title": card["title"],
            "source_url": source_url,
            "provider_id": provider,
            "paper_sha256": digest,
            "byte_size": len(content),
            "archive_dir": str(target),
            "pdf_path": str(target / "paper.pdf"),
            "metadata_path": str(target / "metadata.json"),
            "notes_path": str(target / "NOTES.md"),
            "why_archived": why_archived,
            "approval_principal": principal,
            "approved_review_state": state,
            "status": "archived",
            "raw_content_in_canonical_state": False,
            "created_at": utc_now(),
        }
        try:
            archive_row_id = self.store.put(
                "scholarly_paper_archive", payload,
                sensitivity="ordinary", privacy_mode="normal", actor=principal,
                object_id=archive_id,
            )
        except Exception:
            shutil.rmtree(target, ignore_errors=True)
            raise
        self.store.link(card_id, archive_row_id, "archived_as", actor=principal)
        return {"status": "archived", "archive_id": archive_row_id, **payload}


__all__ = ["ScholarlyArchiveError", "ScholarlyPaperArchiveGateway"]
