"""The ``Events`` resource: ``GET /v1/events``, ``GET /v1/events/{id}``."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Event


class Events(APIResource):
    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Event:
        """Retrieves an event. Kept for 90 days."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/events/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Event.from_dict(data)

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        type: Optional[List[str]] = None,  # noqa: A002 (matches the API's own field name)
        created_after: Optional[str] = None,
        created_before: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Event]:
        """Lists events. Needs ``account:read``.

        ``type`` is one or more event type names, e.g.
        ``["render.completed", "workflow.*"]``.
        """
        params = compact(
            limit=limit,
            starting_after=starting_after,
            type=type,
            created_after=created_after,
            created_before=created_before,
        )

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/events",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Event.from_dict, params)
