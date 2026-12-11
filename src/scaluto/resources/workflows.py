"""The ``Workflows`` resource: CRUD, pause/resume, and triggering/listing runs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

from .._base_client import BaseClient
from .._pagination import Page, paginate
from .._polling import DEFAULT_POLL_INTERVAL, DEFAULT_POLL_TIMEOUT, poll
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Workflow, WorkflowDetail, WorkflowRun


def _is_terminal_run(run: WorkflowRun) -> bool:
    return run.status in ("succeeded", "partial", "failed", "skipped")


class WorkflowRuns(APIResource):
    """``POST/GET /v1/workflows/{id}/runs``, ``GET /v1/workflows/{id}/runs/{run_id}``."""

    def trigger(
        self,
        workflow_id: str,
        *,
        data: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WorkflowRun:
        """Runs a workflow now, outside its normal trigger. ``409`` if the
        workflow is paused."""
        body = compact(data=dict(data) if data is not None else None)
        response: Dict[str, Any] = self._client.request(
            "POST",
            f"/workflows/{path_segment(workflow_id)}/runs",
            json_body=body,
            has_json_body=True,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WorkflowRun.from_dict(response)

    def trigger_and_poll(
        self,
        workflow_id: str,
        *,
        data: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        poll_interval: float = DEFAULT_POLL_INTERVAL,
        poll_timeout: float = DEFAULT_POLL_TIMEOUT,
    ) -> WorkflowRun:
        """Like :meth:`trigger`, but polls until the run reaches a terminal status."""
        run = self.trigger(
            workflow_id,
            data=data,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        if _is_terminal_run(run) or run.id is None:
            return run
        return self.poll(workflow_id, run.id, interval=poll_interval, timeout=poll_timeout)

    def retrieve(
        self,
        workflow_id: str,
        run_id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WorkflowRun:
        """Retrieves a workflow run."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/workflows/{path_segment(workflow_id)}/runs/{path_segment(run_id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WorkflowRun.from_dict(data)

    def poll(
        self,
        workflow_id: str,
        run_id: str,
        *,
        interval: float = DEFAULT_POLL_INTERVAL,
        timeout: float = DEFAULT_POLL_TIMEOUT,
    ) -> WorkflowRun:
        """Polls a workflow run until it reaches ``"succeeded"``, ``"partial"``,
        ``"failed"`` or ``"skipped"``."""
        return poll(
            lambda: self.retrieve(workflow_id, run_id),
            _is_terminal_run,
            interval=interval,
            timeout=timeout,
        )

    def list(
        self,
        workflow_id: str,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        status: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[WorkflowRun]:
        """Lists a workflow's runs."""
        params = compact(limit=limit, starting_after=starting_after, status=status)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                f"/workflows/{path_segment(workflow_id)}/runs",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, WorkflowRun.from_dict, params)


class Workflows(APIResource):
    """A deliberately narrower write shape than the app's own save: one
    webhook destination, no spreadsheet row source. See docs/api.md#workflows.
    """

    def __init__(self, client: BaseClient) -> None:
        super().__init__(client)
        self.runs = WorkflowRuns(client)

    def create(
        self,
        *,
        name: Optional[str] = None,
        template_id: Optional[str] = None,
        format: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        variables: Optional[Dict[str, Any]] = None,
        trigger: Optional[str] = None,
        schedule: Optional[Dict[str, Any]] = None,
        timezone: Optional[str] = None,
        destination_webhook_url: Optional[str] = None,
        destination_headers: Optional[Mapping[str, str]] = None,
        destination_secret: Optional[str] = None,
        enabled: Optional[bool] = None,
        hold_for_approval: Optional[bool] = None,
        rotate_trigger_token: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Workflow:
        """Creates a workflow."""
        body = compact(
            name=name,
            template_id=template_id,
            format=format,
            width=width,
            height=height,
            variables=variables,
            trigger=trigger,
            schedule=schedule,
            timezone=timezone,
            destination_webhook_url=destination_webhook_url,
            destination_headers=dict(destination_headers)
            if destination_headers is not None
            else None,
            destination_secret=destination_secret,
            enabled=enabled,
            hold_for_approval=hold_for_approval,
            rotate_trigger_token=rotate_trigger_token,
        )
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/workflows",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Workflow.from_dict(data)

    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> WorkflowDetail:
        """Retrieves a workflow, with its inputs."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/workflows/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return WorkflowDetail.from_dict(data)

    def update(
        self,
        id: str,
        *,
        name: Optional[str] = None,
        template_id: Optional[str] = None,
        format: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        variables: Optional[Dict[str, Any]] = None,
        trigger: Optional[str] = None,
        schedule: Optional[Dict[str, Any]] = None,
        timezone: Optional[str] = None,
        destination_webhook_url: Optional[str] = None,
        destination_headers: Optional[Mapping[str, str]] = None,
        destination_secret: Optional[str] = None,
        enabled: Optional[bool] = None,
        hold_for_approval: Optional[bool] = None,
        rotate_trigger_token: Optional[bool] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Workflow:
        """Partially updates a workflow — only the fields you pass are changed."""
        body = compact(
            name=name,
            template_id=template_id,
            format=format,
            width=width,
            height=height,
            variables=variables,
            trigger=trigger,
            schedule=schedule,
            timezone=timezone,
            destination_webhook_url=destination_webhook_url,
            destination_headers=dict(destination_headers)
            if destination_headers is not None
            else None,
            destination_secret=destination_secret,
            enabled=enabled,
            hold_for_approval=hold_for_approval,
            rotate_trigger_token=rotate_trigger_token,
        )
        data: Dict[str, Any] = self._client.request(
            "PATCH",
            f"/workflows/{path_segment(id)}",
            json_body=body,
            has_json_body=True,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Workflow.from_dict(data)

    def delete(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        """Deletes a workflow."""
        self._client.request(
            "DELETE",
            f"/workflows/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        template_id: Optional[str] = None,
        enabled: Optional[bool] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Workflow]:
        """Lists workflows."""
        params = compact(
            limit=limit, starting_after=starting_after, template_id=template_id, enabled=enabled
        )

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/workflows",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Workflow.from_dict, params)

    def pause(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Workflow:
        """Pauses a workflow."""
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/workflows/{path_segment(id)}/pause",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Workflow.from_dict(data)

    def resume(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Workflow:
        """Resumes a paused workflow."""
        data: Dict[str, Any] = self._client.request(
            "POST",
            f"/workflows/{path_segment(id)}/resume",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Workflow.from_dict(data)
