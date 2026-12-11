from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_create_serializes_the_request_body(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        201, {"id": "rnd_1", "object": "render", "status": "completed", "url": "https://x"}
    )

    client.renders.create(
        template_id=12,
        modifications={"title": {"text": "Launch day"}},
        output={"format": "png", "mode": "sync"},
        metadata={"order_id": "8841"},
        external_id="order-8841",
    )

    call = mock_opener.calls[0]
    assert call.method == "POST"
    assert call.url == "https://api.scaluto.com/v1/renders"
    assert call.json_body == {
        "template_id": 12,
        "modifications": {"title": {"text": "Launch day"}},
        "output": {"format": "png", "mode": "sync"},
        "metadata": {"order_id": "8841"},
        "external_id": "order-8841",
    }
    assert call.header("Content-Type") == "application/json"


def test_create_omits_unset_fields_from_the_body(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(201, {"id": "rnd_1", "object": "render", "status": "completed"})
    client.renders.create(template_id=12)
    assert mock_opener.calls[0].json_body == {"template_id": 12}


def test_create_accepts_uuid_or_number_template_id(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(201, {"id": "rnd_1", "object": "render", "status": "completed"})
    client.renders.create(template_id="8f2a9c3e-aaaa-bbbb-cccc-000000000000")
    assert mock_opener.calls[0].json_body["template_id"] == "8f2a9c3e-aaaa-bbbb-cccc-000000000000"


def test_create_response_deserializes_into_a_render(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        201,
        {
            "id": "rnd_5d3a8f0e6b0c4f58",
            "object": "render",
            "status": "completed",
            "output": {
                "format": "png",
                "width": 1200,
                "height": 630,
                "mode": "sync",
                "webhook_url": None,
            },
            "url": "https://api.scaluto.com/v1/files/rnd_5d3a8f0e.../Qm9r",
            "expires_at": "2026-12-19T10:21:00Z",
            "credits_used": 1,
            "credits_remaining": 1432,
            "ignored_modifications": [],
            "error": None,
            "metadata": {"order_id": "8841"},
            "external_id": "order-8841",
            "created_at": "2026-11-19T10:21:00Z",
            "completed_at": "2026-11-19T10:21:02Z",
        },
    )
    render = client.renders.create(template_id=12)
    assert render.id == "rnd_5d3a8f0e6b0c4f58"
    assert render.status == "completed"
    assert render.output is not None and render.output.width == 1200
    assert render.credits_used == 1
    assert render.metadata == {"order_id": "8841"}


def test_retrieve_builds_the_right_path(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "processing"})
    render = client.renders.retrieve("rnd_1")
    assert mock_opener.calls[0].method == "GET"
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/renders/rnd_1"
    assert render.status == "processing"


def test_list_sends_query_params(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.renders.list(status="completed", limit=5, template_id="tpl_1", external_id="order-1")
    url = mock_opener.calls[0].url
    assert "status=completed" in url
    assert "limit=5" in url
    assert "template_id=tpl_1" in url
    assert "external_id=order-1" in url


def test_force_regenerate_is_sent_when_true(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(201, {"id": "rnd_1", "object": "render", "status": "completed"})
    client.renders.create(template_id=12, force_regenerate=True)
    assert mock_opener.calls[0].json_body["force_regenerate"] is True


def test_ignored_modifications_round_trip(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        201,
        {
            "id": "rnd_1",
            "object": "render",
            "status": "completed",
            "ignored_modifications": ["titel", "title.weight"],
        },
    )
    render = client.renders.create(template_id=12, modifications={"titel": {"text": "x"}})
    assert render.ignored_modifications == ["titel", "title.weight"]
