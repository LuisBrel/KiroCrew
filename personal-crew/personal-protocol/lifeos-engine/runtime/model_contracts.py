"""Validation boundary for probabilistic model outputs.

Canonical validation uses full Draft 2020-12.  Live providers receive a second,
strict-subset schema only after compatibility checks: root object, closed object
shapes, every property required, bounded depth/property count, and no remote
references or unsupported conditional/composition features.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import jsonschema


class ContractError(ValueError):
    pass


_PROVIDER_UNSUPPORTED = {
    "$ref", "$defs", "definitions", "allOf", "not", "if", "then", "else",
    "dependentRequired", "dependentSchemas", "patternProperties",
    "unevaluatedProperties", "contains", "propertyNames",
}
_PROVIDER_METADATA = {"$schema", "$id", "title"}
_PROVIDER_ALLOWED = {
    "type", "properties", "required", "additionalProperties", "items", "enum",
    "const", "minLength", "maxLength", "pattern", "minItems", "maxItems",
    "uniqueItems", "minimum", "maximum", "description", "anyOf",
}


class ModelContractRegistry:
    def __init__(self, root):
        self.root = Path(root)
        self.schemas = {}
        self.validators = {}
        self._provider_schemas: dict[str, dict[str, Any]] = {}
        for path in sorted((self.root / "schemas/model_outputs").glob("*.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator.check_schema(schema)
            self.schemas[path.stem] = schema
            self.validators[path.stem] = jsonschema.Draft202012Validator(schema)

    def names(self):
        return sorted(self.schemas)

    def validate(self, contract, payload):
        if contract not in self.schemas:
            raise ContractError("unknown model contract")
        try:
            self.validators[contract].validate(payload)
        except jsonschema.ValidationError as exc:
            raise ContractError(exc.message) from exc
        return payload

    def provider_schema(self, contract: str) -> dict[str, Any]:
        """Return a strict, metadata-free provider schema or fail closed."""
        if contract not in self.schemas:
            raise ContractError("unknown model contract")
        if contract in self._provider_schemas:
            return copy.deepcopy(self._provider_schemas[contract])
        schema = copy.deepcopy(self.schemas[contract])
        property_count = 0
        max_depth = 0

        def walk(value: Any, *, path: str, depth: int) -> Any:
            nonlocal property_count, max_depth
            max_depth = max(max_depth, depth)
            if depth > 10:
                raise ContractError("model contract exceeds provider nesting limit")
            if isinstance(value, list):
                return [walk(item, path=f"{path}[]", depth=depth + 1) for item in value]
            if not isinstance(value, dict):
                return value
            keys = set(value)
            forbidden = keys & _PROVIDER_UNSUPPORTED
            if forbidden:
                raise ContractError(
                    f"model contract uses unsupported provider keywords at {path}: "
                    f"{sorted(forbidden)}"
                )
            unknown = keys - _PROVIDER_ALLOWED - _PROVIDER_METADATA
            if unknown:
                raise ContractError(
                    f"model contract uses unknown provider keywords at {path}: "
                    f"{sorted(unknown)}"
                )
            output: dict[str, Any] = {}
            for key, item in value.items():
                if key in _PROVIDER_METADATA:
                    continue
                if key == "properties":
                    if not isinstance(item, dict):
                        raise ContractError(f"properties must be an object at {path}")
                    output[key] = {
                        str(property_name): walk(
                            property_schema,
                            path=f"{path}.properties.{property_name}",
                            depth=depth + 1,
                        )
                        for property_name, property_schema in item.items()
                    }
                else:
                    output[key] = walk(
                        item, path=f"{path}.{key}", depth=depth + 1
                    )
            node_type = output.get("type")
            is_object = node_type == "object" or (
                isinstance(node_type, list) and "object" in node_type
            )
            if is_object or "properties" in output:
                properties = output.get("properties")
                if not isinstance(properties, dict):
                    raise ContractError(f"object schema lacks properties at {path}")
                if output.get("additionalProperties") is not False:
                    raise ContractError(
                        f"object schema must set additionalProperties=false at {path}"
                    )
                required = output.get("required")
                if not isinstance(required, list) or set(required) != set(properties):
                    raise ContractError(
                        f"every provider-schema property must be required at {path}"
                    )
                if len(required) != len(set(required)):
                    raise ContractError(f"duplicate required keys at {path}")
                property_count += len(properties)
            return output

        normalized = walk(schema, path="$", depth=0)
        if normalized.get("type") != "object":
            raise ContractError("provider model contract root must be an object")
        if property_count > 100:
            raise ContractError("model contract exceeds provider property limit")
        if max_depth > 10:
            raise ContractError("model contract exceeds provider nesting limit")
        encoded = json.dumps(normalized, ensure_ascii=False, sort_keys=True)
        if len(encoded.encode("utf-8")) > 100_000:
            raise ContractError("model contract exceeds provider schema byte limit")
        self._provider_schemas[contract] = normalized
        return copy.deepcopy(normalized)
