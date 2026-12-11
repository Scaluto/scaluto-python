from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_me(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "account",
            "workspace": {"id": "ws_1", "name": "Acme"},
            "key": {"id": "key_1", "name": "Zapier"},
            "scopes": ["renders:write"],
            "permissions": None,
            "plan": "growth",
            "credits_remaining": 1432,
        },
    )
    me = client.account.me()
    assert me.workspace == {"id": "ws_1", "name": "Acme"}
    assert me.scopes == ["renders:write"]


def test_get_usage_sends_from_to_params(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"day": "2026-11-01", "images": 3, "credits": 3}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    usage = client.account.get_usage(from_="2026-11-01", to="2026-11-30")
    url = mock_opener.calls[0].url
    assert "from=2026-11-01" in url
    assert "to=2026-11-30" in url
    assert isinstance(usage, list)
    assert usage[0].images == 3


def test_credits_ledger_is_paginated(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    page = client.account.get_credits_ledger()
    assert page.data == []
    assert page.get_next_page() is None


def test_get_plan(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"object": "plan", "id": "growth", "monthly_credits": 5000})
    plan = client.account.get_plan()
    assert plan.monthly_credits == 5000
