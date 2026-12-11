"""The ``Documents`` resource: ``POST /v1/documents``, ``GET /v1/documents/{id}``,
``POST /v1/documents/{id}/retry``.

Rendering a multi-page template is always asynchronous — there is no
``sync`` mode here, unlike single-page renders.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional, Union

from .._polling import DEFAULT_POLL_INTERVAL, DEFAULT_POLL_TIMEOUT, poll
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Document

TemplateId = Union[str, int]


def _is_terminal(document: Document) -> bool:
    return document.status in ("succeeded", "failed", "partial")


class Documents(APIResource):
    """Renders a multi-page template as an async document job.

    ``output.modes`` decides the format(s) (``"images"``, ``"pdf"``, or
    both) independently of how many pages the job renders: a page is
    rendered once no matter how many modes ask for it, and a job's
    ``credits_used`` counts pages rendered, never pages times modes.
    """

    def create(
        self,
        template_id: TemplateId,
        output_modes: List[str],
        *,
        pages: Optional[List[str]] = None,
        variables: Optional[Dict[str, Any]] = None,
        webhook_url: Optional[str] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Document:
        """Starts a document job. Always asynchronous — poll :meth:`retrieve`
        or use :meth:`create_and_poll`.

        ``pages``: page ids (``pg_...``) to render. Omit, or send an empty
        list, to render every visible page.
        """
        body = compact(
            template_id=template_id,
            pages=pages,
            variables=variables,
            output={"modes": output_modes},
            webhook_url=webhook_url,
            metadata=dict(metadata) if metadata is not None else None,
            external_id=external_id,
        )
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/documents",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Document.from_dict(data)

    def create_and_poll(
        self,
        template_id: TemplateId,
        output_modes: List[str],
        *,
        pages: Optional[List[str]] = None,
        variables: Optional[Dict[str, Any]] = None,
        webhook_url: Optional[str] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        poll_interval: float = DEFAULT_POLL_INTERVAL,
        poll_timeout: float = DEFAULT_POLL_TIMEOUT,
    ) -> Document:
        """Like :meth:`create`, but polls until the job reaches a terminal status."""
        document = self.create(
            template_id,
            output_modes,
            pages=pages,
            variables=variables,
            webhook_url=webhook_url,
            metadata=metadata,
            external_id=external_id,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        if _is_terminal(document) or document.id is None:
            return document
        return self.poll(document.id, interval=poll_interval, timeout=poll_timeout)

    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Document:
        """Polls (fetches the current state of) a document job."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/documents/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Document.from_dict(data)

    def poll(
        self,
        id: str,
        *,
        interval: float = DEFAULT_POLL_INTERVAL,
        timeout: float = DEFAULT_POLL_TIMEOUT,
    ) -> Document:
        """Polls a document job until it reaches ``"succeeded"``, ``"partial"``
        or ``"failed"``."""
        return poll(lambda: self.retrieve(id), _is_terminal, interval=interval, timeout=timeout)

    def retry(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Document:
        """Re-queues only the pages still in a failed state; pages that already
        succeeded are left exactly as they are. ``409`` if there are none to retry."""
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/documents/{path_segment(id)}/retry",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Document.from_dict(data)
