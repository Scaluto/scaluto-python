"""The ``Files`` resource: ``GET /v1/files/{id}/{signature}``, the one endpoint
that returns bytes, not JSON.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Optional

from .._resource import APIResource
from .._utils import path_segment


@dataclass
class RenderFile:
    """The raw bytes behind a render's (or document's) signed ``url``."""

    data: bytes
    #: e.g. ``"image/png"``.
    content_type: Optional[str]


class Files(APIResource):
    def retrieve(
        self,
        id: str,
        signature: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> RenderFile:
        """Fetches the bytes behind a render's signed ``url``
        (``GET /v1/files/{id}/{signature}``).

        This endpoint needs no API key — it's the public link a render's
        ``url`` field already points at. Most integrations never call this
        directly and just use ``render.url`` as-is (in an ``<img>`` tag,
        stored, emailed); reach for this method only when you need the
        bytes themselves, e.g. to re-upload them elsewhere.
        """
        response = self._client.request_binary(
            "GET",
            f"/files/{path_segment(id)}/{path_segment(signature)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        content_type = response.headers.get("Content-Type") or response.headers.get("content-type")
        return RenderFile(data=response.body, content_type=content_type)
