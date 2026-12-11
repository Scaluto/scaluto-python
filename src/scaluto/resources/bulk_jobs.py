"""The ``BulkJobs`` resource: ``POST/GET /v1/bulk-jobs`` and friends.

A bulk job renders many images from one template against rows of a CSV. On
``/v1`` today it's a tracking object, not a one-call pipeline — create it to
register the spreadsheet and get a row count, then report progress as you
go. Downloading results is not available on ``/v1`` yet (see
docs/api.md#not-in-the-api-yet).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import BulkJob


class BulkJobs(APIResource):
    def create(
        self,
        *,
        file_name: str,
        csv: str,
        template_id: Optional[str] = None,
        format: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        folder_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> BulkJob:
        """Starts a bulk render run from CSV text (1-500 data rows).

        ``template_id`` here is the template's ``tpl_...`` id (not the
        render-path number/UUID) — leave it out for an inline design.
        """
        body = compact(
            file_name=file_name,
            csv=csv,
            template_id=template_id,
            format=format,
            width=width,
            height=height,
            folder_id=folder_id,
        )
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/bulk-jobs",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return BulkJob.from_dict(data)

    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> BulkJob:
        """Retrieves a bulk render run."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/bulk-jobs/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return BulkJob.from_dict(data)

    def update(
        self,
        id: str,
        *,
        failed_count: Optional[int] = None,
        status: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> BulkJob:
        """Updates a bulk run's status (``"running"``/``"stopped"``) or failed count."""
        body = compact(failed_count=failed_count, status=status)
        data: Dict[str, Any] = self._client.request(
            "PATCH",
            f"/bulk-jobs/{path_segment(id)}",
            json_body=body,
            has_json_body=True,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return BulkJob.from_dict(data)

    def delete(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        """Deletes a bulk render run, its history entry, its ledger rows and its
        stored objects."""
        self._client.request(
            "DELETE",
            f"/bulk-jobs/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[BulkJob]:
        """Lists bulk render runs."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/bulk-jobs",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, BulkJob.from_dict, params)

    def complete(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> BulkJob:
        """Closes a bulk run."""
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/bulk-jobs/{path_segment(id)}/complete",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return BulkJob.from_dict(data)
