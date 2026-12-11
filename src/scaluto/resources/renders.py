"""The ``Renders`` resource: ``POST/GET /v1/renders``, ``GET /v1/renders/{id}``."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional, Union

from .._pagination import Page, paginate
from .._polling import DEFAULT_POLL_INTERVAL, DEFAULT_POLL_TIMEOUT, poll
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Render

TemplateId = Union[str, int]


def _is_terminal(render: Render) -> bool:
    return render.status in ("completed", "failed")


class Renders(APIResource):
    """Renders a template, synchronously or asynchronously.

    See docs/api.md#renders. ``template_id`` here accepts the template's
    **number** (the small integer shown in the editor's API tab, e.g.
    ``12``) or its raw UUID — *not* the ``tpl_...`` id ``GET /v1/templates``
    returns (that form is for bulk jobs, workflows and webhook endpoints).
    """

    def create(
        self,
        template_id: TemplateId,
        *,
        modifications: Optional[Dict[str, Any]] = None,
        output: Optional[Dict[str, Any]] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        force_regenerate: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Render:
        """Renders a template.

        Synchronous by default for stills/PDFs (waits up to 30s and returns
        the finished render); a ``gif``, or setting ``output["mode"] =
        "async"`` / ``output["webhook_url"]``, returns immediately with
        ``status: "processing"`` — poll :meth:`retrieve`/:meth:`poll`, or
        use :meth:`create_and_poll`.

        Pass ``idempotency_key`` if you might retry this call — see
        docs/api.md#idempotency-keys.
        """
        body = compact(
            template_id=template_id,
            modifications=modifications,
            output=output,
            metadata=dict(metadata) if metadata is not None else None,
            external_id=external_id,
            force_regenerate=force_regenerate,
        )
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/renders",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Render.from_dict(data)

    def create_and_poll(
        self,
        template_id: TemplateId,
        *,
        modifications: Optional[Dict[str, Any]] = None,
        output: Optional[Dict[str, Any]] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        force_regenerate: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        poll_interval: float = DEFAULT_POLL_INTERVAL,
        poll_timeout: float = DEFAULT_POLL_TIMEOUT,
    ) -> Render:
        """Like :meth:`create`, but if the render comes back still
        ``"processing"`` (either because it was asynchronous, or a sync
        request's 30s wait ran out), keeps polling :meth:`retrieve` until it
        reaches ``"completed"`` or ``"failed"``."""
        render = self.create(
            template_id,
            modifications=modifications,
            output=output,
            metadata=metadata,
            external_id=external_id,
            force_regenerate=force_regenerate,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        if _is_terminal(render) or render.id is None:
            return render
        return self.poll(render.id, interval=poll_interval, timeout=poll_timeout)

    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Render:
        """Retrieves a render. Records are kept for 90 days."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/renders/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Render.from_dict(data)

    def poll(
        self,
        id: str,
        *,
        interval: float = DEFAULT_POLL_INTERVAL,
        timeout: float = DEFAULT_POLL_TIMEOUT,
    ) -> Render:
        """Polls a render until it reaches ``"completed"`` or ``"failed"``."""
        return poll(lambda: self.retrieve(id), _is_terminal, interval=interval, timeout=timeout)

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        external_id: Optional[str] = None,
        status: Optional[str] = None,
        template_id: Optional[str] = None,
        created_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Render]:
        """Lists renders, newest first."""
        params = compact(
            limit=limit,
            starting_after=starting_after,
            external_id=external_id,
            status=status,
            template_id=template_id,
            created_after=created_after,
        )

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/renders",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Render.from_dict, params)
