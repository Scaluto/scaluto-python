"""The ``Webhooks`` resource: webhook *endpoints* (event subscriptions) and
their delivery log.

This is a separate subscription mechanism from a render's own
``output.webhook_url`` or a workflow's ``destination_webhook_url`` — see
``scaluto.webhooks.signature`` for the two distinct signing schemes.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

from .._base_client import BaseClient
from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import WebhookDelivery, WebhookEndpoint


class WebhookDeliveries(APIResource):
    """``GET /v1/webhooks/{id}/deliveries``, ``POST .../redeliver``."""

    def list(
        self,
        webhook_id: str,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[WebhookDelivery]:
        """A webhook endpoint's delivery log. Kept 14 days."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                f"/webhooks/{path_segment(webhook_id)}/deliveries",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, WebhookDelivery.from_dict, params)

    def redeliver(
        self,
        webhook_id: str,
        delivery_id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WebhookDelivery:
        """Sends the same event again, as a new delivery."""
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/webhooks/{path_segment(webhook_id)}/deliveries/{path_segment(delivery_id)}/redeliver",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WebhookDelivery.from_dict(data)


class Webhooks(APIResource):
    def __init__(self, client: BaseClient) -> None:
        super().__init__(client)
        self.deliveries = WebhookDeliveries(client)

    def create(
        self,
        *,
        url: str,
        events: List[str],
        template_id: Optional[str] = None,
        description: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WebhookEndpoint:
        """Subscribes a webhook endpoint.

        Uniqueness key is ``(workspace, url)``: a retry with the same
        ``url`` returns the existing endpoint with ``200``, its ``events``
        untouched, rather than creating a duplicate — so this is safe to
        call again without an idempotency key (the API doesn't document one
        for this endpoint).

        ``secret`` (``whsec_...``) is present on the returned object only
        when this call actually created the endpoint — store it
        immediately; it is not shown again until you :meth:`rotate_secret`.
        """
        body = compact(url=url, events=events, template_id=template_id, description=description)
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/webhooks",
            json_body=body,
            has_json_body=True,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WebhookEndpoint.from_dict(data)

    def list(
        self,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> List[WebhookEndpoint]:
        """Lists webhook endpoints. Not paginated — up to 20 per workspace."""
        envelope: Dict[str, Any] = self._client.request(
            "GET",
            "/webhooks",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return [WebhookEndpoint.from_dict(item) for item in envelope.get("data", [])]

    def update(
        self,
        id: str,
        *,
        url: Optional[str] = None,
        events: Optional[List[str]] = None,
        status: Optional[str] = None,
        description: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WebhookEndpoint:
        """Changes a webhook endpoint's url, events, status or description."""
        body = compact(url=url, events=events, status=status, description=description)
        data: Dict[str, Any] = self._client.request(
            "PATCH",
            f"/webhooks/{path_segment(id)}",
            json_body=body,
            has_json_body=True,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WebhookEndpoint.from_dict(data)

    def delete(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        """Unsubscribes a webhook endpoint.

        Idempotent: deleting an already-gone id still answers ``200``.
        Returns ``{"id", "object": "webhook_endpoint", "deleted": True}``.
        """
        data: Dict[str, Any] = self._client.request(
            "DELETE",
            f"/webhooks/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return data

    def rotate_secret(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WebhookEndpoint:
        """Issues a new signing secret; the old one keeps signing for 24 hours.

        Returns the new secret once, on the response's ``secret`` field.
        """
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/webhooks/{path_segment(id)}/rotate-secret",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WebhookEndpoint.from_dict(data)

    def test(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        """Sends a sample ``ping`` event now, outside the queue.

        Returns ``{"ok", "status_code", "message"}`` with ``200 OK``
        regardless of what your endpoint returned — check ``ok``.
        """
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/webhooks/{path_segment(id)}/test",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return data
