"""The ``Projects`` resource: read-only, plus analytics."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Project, ProjectAnalytics


class Projects(APIResource):
    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Project:
        """Retrieves a project."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/projects/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Project.from_dict(data)

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Project]:
        """Lists projects."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/projects",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Project.from_dict, params)

    def analytics(
        self,
        id: str,
        *,
        days: Optional[int] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> ProjectAnalytics:
        """Summarizes a project's rendered work over a window (default 30 days, max 365)."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/projects/{path_segment(id)}/analytics",
            query=compact(days=days),
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return ProjectAnalytics.from_dict(data)
