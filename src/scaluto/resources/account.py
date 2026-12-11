"""The ``Account`` tag's endpoints: who's calling, plan, usage, credits, members, audit log."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact
from ..types.generated import AuditEvent, LedgerEntry, Me, Member, Plan, UsageDay


class Account(APIResource):
    def me(
        self,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Me:
        """Who is calling, and in which workspace.

        The connection test a Zapier/n8n/Make integration runs when a key
        is pasted in.
        """
        data: Dict[str, Any] = self._client.request(
            "GET",
            "/me",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Me.from_dict(data)

    def get_plan(
        self,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Plan:
        """This workspace's current plan, limits and renewal. Needs ``account:read``."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            "/plan",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Plan.from_dict(data)

    def get_usage(
        self,
        *,
        from_: Optional[str] = None,
        to: Optional[str] = None,
        group_by: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> List[UsageDay]:
        """Rendered images and credits spent, by day. Needs ``account:read``.

        Not paginated — bounded by ``from_``/``to``. (Named ``from_`` because
        ``from`` is a Python keyword; it's sent to the API as ``from``.)
        """
        params = compact(**{"from": from_, "to": to, "group_by": group_by})
        envelope: Dict[str, Any] = self._client.request(
            "GET",
            "/usage",
            query=params,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return [UsageDay.from_dict(item) for item in envelope.get("data", [])]

    def get_credits_ledger(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[LedgerEntry]:
        """Paged credit movements. Needs ``account:read``."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/credits/ledger",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, LedgerEntry.from_dict, params)

    def list_members(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Member]:
        """Lists workspace members. Needs the **sensitive** ``members:manage`` scope."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/members",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Member.from_dict, params)

    def list_audit_log(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[AuditEvent]:
        """Lists the workspace's audit log. Needs the **sensitive** ``audit:read`` scope."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/audit-log",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, AuditEvent.from_dict, params)
