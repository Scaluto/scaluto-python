from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_create_returns_secret_only_on_201(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        201,
        {
            "id": "we_1",
            "object": "webhook_endpoint",
            "url": "https://example.com/hooks",
            "events": ["render.*"],
            "status": "active",
            "secret": "whsec_abc123",
        },
    )
    endpoint = client.webhooks.create(url="https://example.com/hooks", events=["render.*"])
    assert endpoint.secret == "whsec_abc123"
    assert mock_opener.calls[0].json_body == {
        "url": "https://example.com/hooks",
        "events": ["render.*"],
    }


def test_create_duplicate_url_returns_200_without_secret(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200,
        {
            "id": "we_1",
            "object": "webhook_endpoint",
            "url": "https://example.com/hooks",
            "events": ["render.completed"],
            "status": "active",
        },
    )
    endpoint = client.webhooks.create(url="https://example.com/hooks", events=["render.*"])
    assert endpoint.secret is None


def test_list_returns_plain_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"id": "we_1", "object": "webhook_endpoint", "url": "https://x"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    endpoints = client.webhooks.list()
    assert isinstance(endpoints, list)
    assert endpoints[0].id == "we_1"


def test_delete_is_idempotent_shaped(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "we_1", "object": "webhook_endpoint", "deleted": True})
    result = client.webhooks.delete("we_1")
    assert result == {"id": "we_1", "object": "webhook_endpoint", "deleted": True}


def test_rotate_secret(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"id": "we_1", "object": "webhook_endpoint", "secret": "whsec_new"}
    )
    endpoint = client.webhooks.rotate_secret("we_1")
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/webhooks/we_1/rotate-secret"
    assert endpoint.secret == "whsec_new"


def test_test_endpoint_checks_ok_field(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"ok": False, "status_code": 500, "message": "endpoint errored"}
    )
    result = client.webhooks.test("we_1")
    assert result["ok"] is False


def test_deliveries_list_and_redeliver(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"id": "del_1", "object": "webhook_delivery", "status": "succeeded"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    page = client.webhooks.deliveries.list("we_1")
    assert page.data[0].id == "del_1"

    mock_opener.queue_response(
        200, {"id": "del_2", "object": "webhook_delivery", "status": "queued"}
    )
    delivery = client.webhooks.deliveries.redeliver("we_1", "del_1")
    assert (
        mock_opener.calls[1].url
        == "https://api.scaluto.com/v1/webhooks/we_1/deliveries/del_1/redeliver"
    )
    assert delivery.status == "queued"
