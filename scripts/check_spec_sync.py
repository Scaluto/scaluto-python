#!/usr/bin/env python3
"""Checks whether the vendored openapi/openapi.json is stale relative to the
Scaluto backend's own copy (internal/openapi/openapi_test.go in that repo
enforces that *that* copy matches the live routes — this script only checks
that our vendored copy matches the backend's, not that either matches
production).

Usage:

    SCALUTO_BACKEND_OPENAPI_PATH=../scaluto/docs/openapi.json python scripts/check_spec_sync.py

With no path set, it just prints the vendored spec's version and a content
hash so a maintainer can compare by hand against the backend repo.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDORED_PATH = ROOT / "openapi" / "openapi.json"


def _hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]


def main() -> int:
    vendored = VENDORED_PATH.read_text()
    vendored_spec = json.loads(vendored)
    backend_path = os.environ.get("SCALUTO_BACKEND_OPENAPI_PATH")

    print(f"Vendored spec: version {vendored_spec['info']['version']}, sha256:{_hash(vendored)}")

    if not backend_path:
        print(
            "Set SCALUTO_BACKEND_OPENAPI_PATH to the backend repo's docs/openapi.json "
            "to diff automatically. Skipping."
        )
        return 0

    backend_file = Path(backend_path)
    if not backend_file.exists():
        print(f"SCALUTO_BACKEND_OPENAPI_PATH does not exist: {backend_path}", file=sys.stderr)
        return 1

    backend = backend_file.read_text()
    if _hash(backend) == _hash(vendored):
        print("In sync.")
        return 0

    print(
        "\n".join(
            [
                "Out of sync with the backend OpenAPI spec.",
                "",
                f"  vendored: sha256:{_hash(vendored)}",
                f"  backend:  sha256:{_hash(backend)}",
                "",
                "Run:",
                f'  cp "{backend_path}" openapi/openapi.json',
                "  python scripts/generate_types.py",
                "  git diff --stat src/scaluto/types/generated.py",
                "",
                "Then review the diff, update any handwritten resource code the new/changed",
                "fields affect, and bump the package version according to semver before releasing.",
            ]
        ),
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
