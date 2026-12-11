from __future__ import annotations

import pytest

from scaluto import APIConnectionTimeoutError, Scaluto
from scaluto._polling import poll

from .helpers.mock_transport import MockOpener


def test_poll_returns_as_soon_as_is_done_is_true() -> None:
    calls = {"n": 0}

    def fetch() -> int:
        calls["n"] += 1
        return calls["n"]

    result = poll(fetch, lambda n: n >= 3, interval=0, timeout=10, sleep=lambda _: None)
    assert result == 3
    assert calls["n"] == 3


def test_poll_times_out_without_reaching_a_terminal_state() -> None:
    sleeps: list[float] = []

    def fetch() -> str:
        return "processing"

    with pytest.raises(APIConnectionTimeoutError):
        poll(fetch, lambda s: s == "done", interval=1, timeout=0.01, sleep=sleeps.append)


def test_render_poll_stops_on_completed(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "processing"})
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "processing"})
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "completed"})

    render = client.renders.poll("rnd_1", interval=0)
    assert render.status == "completed"
    assert len(mock_opener.calls) == 3


def test_render_poll_stops_on_failed_without_raising(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200,
        {"id": "rnd_1", "object": "render", "status": "failed", "error": {"code": "render_failed"}},
    )
    render = client.renders.poll("rnd_1", interval=0)
    assert render.status == "failed"


def test_render_poll_times_out(client: Scaluto, mock_opener: MockOpener) -> None:
    for _ in range(50):
        mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "processing"})
    with pytest.raises(APIConnectionTimeoutError):
        client.renders.poll("rnd_1", interval=0.001, timeout=0.01)


def test_create_and_poll_skips_polling_when_already_terminal(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        201, {"id": "rnd_1", "object": "render", "status": "completed", "url": "https://x"}
    )
    render = client.renders.create_and_poll(template_id=12)
    assert render.status == "completed"
    assert len(mock_opener.calls) == 1


def test_create_and_poll_polls_until_terminal(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(202, {"id": "rnd_1", "object": "render", "status": "processing"})
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "completed"})
    render = client.renders.create_and_poll(template_id=12, poll_interval=0)
    assert render.status == "completed"
    assert len(mock_opener.calls) == 2


def test_document_poll_stops_on_partial(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "doc_1", "object": "document_job", "status": "running"})
    mock_opener.queue_response(200, {"id": "doc_1", "object": "document_job", "status": "partial"})
    document = client.documents.poll("doc_1", interval=0)
    assert document.status == "partial"


def test_workflow_run_poll_stops_on_skipped(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "run_1", "object": "workflow_run", "status": "skipped"})
    run = client.workflows.runs.poll("wf_1", "run_1", interval=0)
    assert run.status == "skipped"
