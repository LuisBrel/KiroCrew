"""JSON Schema catalog discovery and fail-closed validation."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, ClassVar

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None


class SchemaError(ValueError):
    pass


class SchemaRegistry:
    """Immutable schema catalog with safe in-process reuse.

    Loading and meta-validating a large catalog for every short-lived runtime is
    needlessly expensive. ``cached`` reuses a registry only while the complete
    file signature (name, size, nanosecond mtime) remains unchanged.
    """

    _cache: ClassVar[dict[Path, tuple[tuple[tuple[str, int, int], ...], "SchemaRegistry"]]] = {}
    _cache_lock: ClassVar[threading.Lock] = threading.Lock()

    @staticmethod
    def _signature(schema_dir: Path) -> tuple[tuple[str, int, int], ...]:
        rows = []
        for path in sorted(schema_dir.glob("*.schema.json")):
            stat = path.stat()
            rows.append((path.name, stat.st_size, stat.st_mtime_ns))
        return tuple(rows)

    @classmethod
    def cached(cls, schema_dir: str | Path) -> "SchemaRegistry":
        directory = Path(schema_dir).resolve()
        if not directory.is_dir():
            raise SchemaError(f"schema directory not found: {directory}")
        signature = cls._signature(directory)
        with cls._cache_lock:
            cached = cls._cache.get(directory)
            if cached and cached[0] == signature:
                return cached[1]
            registry = cls(directory)
            cls._cache[directory] = (signature, registry)
            return registry

    def __init__(self, schema_dir: str | Path):
        self.schema_dir = Path(schema_dir).resolve()
        self.schemas: dict[str, dict[str, Any]] = {}
        self.validators: dict[str, Any] = {}
        if not self.schema_dir.is_dir():
            raise SchemaError(f"schema directory not found: {self.schema_dir}")
        for path in sorted(self.schema_dir.glob("*.schema.json")):
            try:
                schema = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                raise SchemaError(f"invalid schema JSON {path.name}: {exc}") from exc
            name = path.name[: -len(".schema.json")]
            if name in self.schemas:
                raise SchemaError(f"duplicate schema: {name}")
            if jsonschema is not None:
                try:
                    jsonschema.Draft202012Validator.check_schema(schema)
                except Exception as exc:
                    raise SchemaError(f"invalid schema {path.name}: {exc}") from exc
                self.validators[name] = jsonschema.Draft202012Validator(schema)
            self.schemas[name] = schema
        if not self.schemas:
            raise SchemaError("no canonical schemas discovered")

    def __contains__(self, name: str) -> bool:
        return name in self.schemas

    def names(self) -> list[str]:
        return sorted(self.schemas)

    def validate(self, object_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        if object_type not in self.schemas:
            raise SchemaError(f"unknown canonical object type: {object_type}")
        if not isinstance(payload, dict):
            raise SchemaError("canonical payload must be an object")
        if jsonschema is None:
            raise SchemaError("jsonschema dependency is required")
        try:
            self.validators[object_type].validate(payload)
        except jsonschema.ValidationError as exc:
            path = ".".join(str(item) for item in exc.absolute_path)
            where = f" at {path}" if path else ""
            raise SchemaError(
                f"{object_type} schema validation failed{where}: {exc.message}"
            ) from exc
        return payload
