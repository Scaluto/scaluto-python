"""A minimal ``multipart/form-data`` encoder.

The only endpoint that needs multipart is ``POST /v1/assets`` (uploading an
image). The standard library has no ergonomic multipart encoder, and this
SDK is dependency-free by design (see CONTRIBUTING.md), so this is a small,
purpose-built one rather than a general-purpose MIME implementation.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Tuple

_CRLF = b"\r\n"


def encode_multipart(
    *,
    fields: Mapping[str, str],
    file_field_name: str,
    filename: str,
    content_type: str,
    file_bytes: bytes,
) -> Tuple[bytes, str]:
    """Encodes ``fields`` plus one file part as a ``multipart/form-data`` body.

    Returns ``(body_bytes, content_type_header)`` — the latter already
    includes the boundary, ready to set as the request's ``Content-Type``.
    """
    boundary = uuid.uuid4().hex
    parts = []

    for name, value in fields.items():
        parts.append(
            b"--"
            + boundary.encode("ascii")
            + _CRLF
            + f'Content-Disposition: form-data; name="{name}"'.encode()
            + _CRLF
            + _CRLF
            + str(value).encode("utf-8")
            + _CRLF
        )

    disposition = (
        f'Content-Disposition: form-data; name="{file_field_name}"; filename="{_escape(filename)}"'
    )
    parts.append(
        b"--"
        + boundary.encode("ascii")
        + _CRLF
        + disposition.encode()
        + _CRLF
        + f"Content-Type: {content_type}".encode()
        + _CRLF
        + _CRLF
        + file_bytes
        + _CRLF
    )

    parts.append(b"--" + boundary.encode("ascii") + b"--" + _CRLF)

    body = b"".join(parts)
    return body, f"multipart/form-data; boundary={boundary}"


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
