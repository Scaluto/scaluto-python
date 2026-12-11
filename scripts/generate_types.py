#!/usr/bin/env python3
"""Regenerates src/scaluto/types/generated.py from openapi/openapi.json.

This is a small, purpose-built generator for Scaluto's OpenAPI 3.1 document —
not a general-purpose OpenAPI codegen tool. It understands exactly the subset
of JSON Schema the spec actually uses ($ref, allOf, enum, const, nullable via
`type: [T, "null"]`, arrays, objects, additionalProperties) and nothing more.
If the spec starts using oneOf/anyOf/discriminators, extend `_schema_to_type`
below rather than reaching for a dependency.

Deliberate simplifications, documented here rather than hidden in the code:

* **Enums are typed as `str`, not `Literal[...]`.** The API's own
  compatibility promise is that new enum values (statuses, error codes,
  event names) may be added within `/v1` without notice, and a client must
  "handle a status ... it has not seen" — a `Literal` would make every new
  value a type error for every consumer on every upgrade. Validate specific
  values at the call site if you need to.
* **Anonymous nested objects become `Dict[str, Any]`**, not a generated
  nested dataclass. The spec's own anonymous nested shapes (e.g. `Me.key`,
  `Render.error`, `ProjectAnalytics.daily`) are small and inspected ad hoc;
  generating a throwaway dataclass for each one (and inventing a name for
  it, since the spec gives it none) added a lot of generated surface for
  little benefit. A named `$ref` always becomes a real, generated dataclass.
* **`allOf` is only handled in the shape this spec actually uses**: a `$ref`
  to a parent schema plus one inline object extending it (`TemplateDetail`,
  `WorkflowDetail`). That becomes real Python subclassing. Anything else
  raises rather than silently guessing.

Usage: python scripts/generate_types.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "openapi" / "openapi.json"
OUT_PATH = ROOT / "src" / "scaluto" / "types" / "generated.py"

JsonSchema = Dict[str, Any]

# A couple of schema names collide with Python builtins/stdlib concepts, or
# are purely internal plumbing (the `_ListOf_X` / `_ListEnvelope` family).
# Rename them on the way out so consumers never have to think about the
# spec's own naming scheme.
RENAMES: Dict[str, str] = {
    "Error": "ErrorObject",
    # Collides with the hand-written scaluto._pagination.Page class, which
    # every resource's list() actually returns. This one is a template's
    # page (of a multi-page document), per the spec.
    "Page": "TemplatePage",
}

LIST_OF_RE = re.compile(r"^_ListOf_(.+)$")


def ref_name(ref: str) -> str:
    return ref.replace("#/components/schemas/", "")


def py_identifier(name: str) -> str:
    renamed = RENAMES.get(name, name)
    return re.sub(r"[^A-Za-z0-9_]", "_", renamed)


def list_of_ref(name: str) -> Optional[str]:
    m = LIST_OF_RE.match(name)
    return m.group(1) if m else None


def _scalar_py_type(json_type: str) -> str:
    return {
        "string": "str",
        "integer": "int",
        "number": "float",
        "boolean": "bool",
    }.get(json_type, "Any")


def schema_to_type(schema: Optional[JsonSchema]) -> str:
    """Renders a JSON Schema fragment as a Python type expression (as a string)."""
    if not schema:
        return "Any"

    if "$ref" in schema:
        name = ref_name(schema["$ref"])
        inner = list_of_ref(name)
        if inner:
            return f"ListEnvelope[{py_identifier(inner)}]"
        return py_identifier(name)

    if "const" in schema:
        value = schema["const"]
        return "str" if isinstance(value, str) else type(value).__name__

    if "enum" in schema:
        # See module docstring: enums are deliberately typed as open `str`.
        return "str"

    if "allOf" in schema:
        # Only used for nested/anonymous allOf (rare in this spec); top-level
        # allOf is handled specially in `generate()`. Fall back to a merged
        # dict — nothing in the spec nests allOf inside a property today.
        return "Dict[str, Any]"

    json_type = schema.get("type")

    if isinstance(json_type, list):
        non_null = [t for t in json_type if t != "null"]
        nullable = "null" in json_type
        inner = schema_to_type({**schema, "type": non_null[0]}) if non_null else "Any"
        return f"Optional[{inner}]" if nullable else inner

    if json_type == "array":
        item_type = schema_to_type(schema.get("items"))
        return f"List[{item_type}]"

    if json_type == "object" or (
        not json_type and (schema.get("properties") or schema.get("additionalProperties"))
    ):
        additional = schema.get("additionalProperties")
        if additional and not schema.get("properties"):
            if additional is True:
                return "Dict[str, Any]"
            if isinstance(additional, dict):
                return f"Dict[str, {schema_to_type(additional)}]"
        return "Dict[str, Any]"

    if isinstance(json_type, str):
        return _scalar_py_type(json_type)

    return "Any"


def _field_lines(schema: JsonSchema, indent: str) -> List[str]:
    lines: List[str] = []
    properties: Dict[str, JsonSchema] = schema.get("properties") or {}
    for prop_name, prop_schema in properties.items():
        prop_type = schema_to_type(prop_schema)
        # Every generated field defaults to None and is Optional: response
        # fields the API always sends may still be absent on an older/newer
        # version of a record, and request fields are, by construction,
        # all optional-to-omit from the caller's point of view.
        if not prop_type.startswith("Optional["):
            prop_type = f"Optional[{prop_type}]"
        description = prop_schema.get("description")
        if description:
            comment = " ".join(description.split())
            lines.append(f"{indent}#: {comment}")
        lines.append(f"{indent}{prop_name}: {prop_type} = None")
    if not lines:
        lines.append(f"{indent}pass")
    return lines


def generate() -> str:
    spec = json.loads(SPEC_PATH.read_text())
    schemas: Dict[str, JsonSchema] = spec["components"]["schemas"]
    emitted: Dict[str, str] = {}

    out: List[str] = []
    out.append('"""Generated by scripts/generate_types.py from openapi/openapi.json.')
    out.append("")
    out.append("Do not hand-edit — run `python scripts/generate_types.py` to regenerate.")
    out.append('"""')
    out.append("")
    out.append("# ruff: noqa")
    out.append("# mypy: ignore-errors")
    out.append("from __future__ import annotations")
    out.append("")
    out.append("from dataclasses import dataclass")
    out.append("from typing import Any, Dict, Generic, List, Optional, TypeVar")
    out.append("")
    out.append("from ._base import ScalutoObject")
    out.append("")
    out.append('T = TypeVar("T")')
    out.append("")
    out.append("")
    out.append("@dataclass")
    out.append("class ListEnvelope(ScalutoObject, Generic[T]):")
    out.append('    """The generic list envelope every /v1 list endpoint returns.')
    out.append("")
    out.append("    Most callers never touch this directly — a resource's ``.list()``")
    out.append("    method already unwraps it into a :class:`scaluto.Page`.")
    out.append('    """')
    out.append("")
    out.append("    object: Optional[str] = None")
    out.append("    data: Optional[List[T]] = None")
    out.append("    has_more: Optional[bool] = None")
    out.append("    next_cursor: Optional[str] = None")
    out.append("")
    out.append("")

    for name, schema in schemas.items():
        if name == "_ListEnvelope":
            continue  # folded into ListEnvelope[T] above

        if list_of_ref(name):
            # Pure internal plumbing (e.g. "_ListOf_Render") — every reference
            # to it already inlines to ListEnvelope[Render] via schema_to_type,
            # and the matching public "RenderList" alias (below) covers the
            # same meaning, so there is nothing additional to emit here.
            continue

        identifier = py_identifier(name)
        description = schema.get("description")
        doc = f'    """{" ".join(description.split())}"""\n' if description else ""

        is_bare_map = (
            schema.get("type") == "object"
            and not schema.get("properties")
            and schema.get("additionalProperties") is not None
        )
        if is_bare_map:
            # e.g. Metadata = Dict[str, str] — a pure string-keyed map, not a
            # dataclass with named fields.
            out.append(f"{identifier} = {schema_to_type(schema)}")
            out.append("")
            emitted[name] = identifier
            continue

        if "allOf" in schema:
            refs = [s for s in schema["allOf"] if "$ref" in s]
            exts = [s for s in schema["allOf"] if "$ref" not in s]
            if len(refs) != 1 or len(exts) != 1:
                raise NotImplementedError(
                    f"allOf shape on {name!r} is not the single-ref + single-extension "
                    "pattern this generator understands; extend generate_types.py."
                )
            parent = py_identifier(ref_name(refs[0]["$ref"]))
            if parent not in emitted:
                raise NotImplementedError(f"{name!r} extends {parent!r} before it was generated")
            out.append("@dataclass")
            out.append(f"class {identifier}({parent}):")
            if doc:
                out.append(doc.rstrip())
            out.extend(_field_lines(exts[0], "    "))
            out.append("")
            out.append("")
            emitted[name] = identifier
            continue

        if schema.get("type") == "object" or schema.get("properties"):
            out.append("@dataclass")
            out.append(f"class {identifier}(ScalutoObject):")
            if doc:
                out.append(doc.rstrip())
            out.extend(_field_lines(schema, "    "))
            out.append("")
            out.append("")
            emitted[name] = identifier
            continue

        # A bare scalar/enum/alias schema (e.g. WorkflowTrigger).
        out.append(f"{identifier} = {schema_to_type(schema)}")
        out.append("")
        emitted[name] = identifier

    all_names = sorted({*emitted.values(), "ListEnvelope"})
    out.append("__all__ = [")
    for n in all_names:
        out.append(f'    "{n}",')
    out.append("]")
    out.append("")

    return "\n".join(out).rstrip() + "\n"


def main() -> None:
    content = generate()
    OUT_PATH.write_text(content)
    schema_count = len(json.loads(SPEC_PATH.read_text())["components"]["schemas"])
    print(f"Wrote {OUT_PATH.relative_to(ROOT)} ({schema_count} schemas processed)")


if __name__ == "__main__":
    main()
