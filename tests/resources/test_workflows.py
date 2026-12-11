from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_create_sends_only_provided_fields(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(201, {"id": "wf_1", "object": "workflow", "name": "Daily"})
    client.workflows.create(name="Daily", template_id="tpl_1", trigger="manual")
    assert mock_opener.calls[0].json_body == {
        "name": "Daily",
        "template_id": "tpl_1",
        "trigger": "manual",
    }


def test_pause_and_resume(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "wf_1", "object": "workflow", "enabled": False})
    client.workflows.pause("wf_1")
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/workflows/wf_1/pause"

    mock_opener.queue_response(200, {"id": "wf_1", "object": "workflow", "enabled": True})
    client.workflows.resume("wf_1")
    assert mock_opener.calls[1].url == "https://api.scaluto.com/v1/workflows/wf_1/resume"


def test_retrieve_returns_detail_with_inputs(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "id": "wf_1",
            "object": "workflow",
            "name": "Daily",
            "inputs": [{"name": "headline", "type": "string", "default": None}],
        },
    )
    detail = client.workflows.retrieve("wf_1")
    assert detail.inputs == [{"name": "headline", "type": "string", "default": None}]


def test_runs_trigger_sends_data(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(202, {"id": "run_1", "object": "workflow_run", "status": "queued"})
    client.workflows.runs.trigger("wf_1", data={"headline": "Hello"})
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/workflows/wf_1/runs"
    assert mock_opener.calls[0].json_body == {"data": {"headline": "Hello"}}


def test_runs_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.workflows.runs.list("wf_1", status="succeeded")
    assert (
        mock_opener.calls[0].url
        == "https://api.scaluto.com/v1/workflows/wf_1/runs?status=succeeded"
    )


def test_destination_headers_are_sent_as_a_dict(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "wf_1", "object": "workflow"})
    client.workflows.update("wf_1", destination_headers={"X-Foo": "bar"})
    assert mock_opener.calls[0].json_body == {"destination_headers": {"X-Foo": "bar"}}
