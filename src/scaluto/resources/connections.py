"""The ``Connections`` resource: read and test only.

Creating, updating or deleting a connection needs a browser to complete its
OAuth flow, so that stays app-only (see docs/api.md#connections).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

from .._resource import APIResource
from .._utils import path_segment
from ..types.generated import Connection


class Connections(APIResource):
    def list(
        self,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> List[Connection]:
        """Lists connections.

        Not paginated — the spec documents no ``limit``/``starting_after``
        on this endpoint, so this returns every connection directly as a
        plain list rather than wrapping it in :class:`scaluto.Page`.
        """
        envelope: Dict[str, Any] = self._client.request(
            "GET",
            "/connections",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return [Connection.from_dict(item) for item in envelope.get("data", [])]

    def test(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        """Tests a connection against its service.

        Returns ``{"ok": bool, "message": str}`` with ``200 OK`` either way
        — check ``ok``, not just that the call didn't raise.
        """
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/connections/{path_segment(id)}/test",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return data
