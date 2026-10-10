"""JSON Schema validation with explicit, bounded local-only reference resolution.

No schema reference can initiate network retrieval. See the canonical source
record jsonschema-referencing for the upstream Registry migration guidance.
"""
from __future__ import annotations
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
import jsonschema
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource
from referencing.jsonschema import DRAFT202012
from .file_safety import bounded_bytes, contained
from .errors import PolicyViolationError


def local_validator(schema_path: Path, root: Path, *, check_formats: bool = False):
    given_root = root.absolute()
    root = root.resolve(strict=True)
    path = schema_path.absolute()
    try:
        relative = path.relative_to(given_root).as_posix()
    except ValueError as error:
        raise PolicyViolationError('SCHEMA_ESCAPE', 'Schema must be inside the selected repository') from error
    path = contained(root, relative, existing=True)
    resources: dict[str, Resource] = {}

    def retrieve(uri: str) -> Resource:
        if uri in resources:
            return resources[uri]
        parsed = urlsplit(uri)
        if parsed.scheme != 'file' or parsed.netloc or parsed.query or parsed.fragment:
            raise NoSuchResource(ref=uri)
        try:
            target = Path(unquote(parsed.path))
            normalized = target.resolve()
            if not normalized.is_relative_to(root) or target.suffix != '.json':
                raise NoSuchResource(ref=uri)
            # Inspect the original path, not just the resolved destination.
            relative_path = target.relative_to(root).as_posix()
            if len(resources) >= 128:
                raise PolicyViolationError('SCHEMA_LIMIT', 'Too many referenced schemas')
            contents = json.loads(bounded_bytes(root, relative_path, 1_000_000))
            if not isinstance(contents, (dict, bool)):
                raise ValueError('A JSON schema must be an object or boolean')
            if isinstance(contents, dict) and '$id' in contents and contents['$id'] != normalized.as_uri():
                raise ValueError('Local schema identities must match their contained file URI')
            resource = Resource.from_contents(contents, default_specification=DRAFT202012)
            resources[uri] = resource
            return resource
        except (OSError, ValueError, PolicyViolationError) as error:
            raise NoSuchResource(ref=uri) from error

    resource = retrieve(path.as_uri())
    schema = resource.contents
    validator_class = jsonschema.validators.validator_for(schema)
    validator_class.check_schema(schema)
    registry = Registry(retrieve=retrieve).with_resource(path.as_uri(), resource)
    envelope = {'$ref': path.as_uri()}
    return validator_class(envelope, registry=registry, format_checker=jsonschema.FormatChecker() if check_formats else None)
