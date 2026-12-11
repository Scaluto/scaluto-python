"""The ``Folders`` resource: read-only."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Folder


class Folders(APIResource):
    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Folder:
        """Retrieves a folder."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/folders/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Folder.from_dict(data)

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        project_id: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Folder]:
        """Lists folders. ``project_id`` (``prj_...``) filters to one project's folders."""
        params = compact(limit=limit, starting_after=starting_after, project_id=project_id)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/folders",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Folder.from_dict, params)
