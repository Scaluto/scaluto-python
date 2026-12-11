from __future__ import annotations

from scaluto import Scaluto

from .helpers.mock_transport import MockOpener


def _render(id: str) -> dict:
    return {"id": id, "object": "render", "status": "completed"}


def test_list_returns_a_page_with_the_first_page_already_fetched(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [_render("rnd_1"), _render("rnd_2")],
            "has_more": False,
            "next_cursor": None,
        },
    )
    page = client.renders.list(limit=2)
    assert [r.id for r in page.data] == ["rnd_1", "rnd_2"]
    assert page.has_more is False
    assert page.next_cursor is None


def test_manual_pagination_via_get_next_page(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {"object": "list", "data": [_render("rnd_1")], "has_more": True, "next_cursor": "cursor_1"},
    )
    mock_opener.queue_response(
        200, {"object": "list", "data": [_render("rnd_2")], "has_more": False, "next_cursor": None}
    )

    page = client.renders.list(limit=1)
    assert [r.id for r in page.data] == ["rnd_1"]

    next_page = page.get_next_page()
    assert next_page is not None
    assert [r.id for r in next_page.data] == ["rnd_2"]
    assert next_page.get_next_page() is None

    # The cursor was forwarded as `starting_after` on the second request.
    assert mock_opener.calls[1].url.endswith(
        "starting_after=cursor_1"
    ) or "starting_after=cursor_1" in (mock_opener.calls[1].url)


def test_automatic_iteration_fetches_every_page_lazily(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200,
        {"object": "list", "data": [_render("rnd_1")], "has_more": True, "next_cursor": "cursor_1"},
    )
    mock_opener.queue_response(
        200,
        {"object": "list", "data": [_render("rnd_2")], "has_more": True, "next_cursor": "cursor_2"},
    )
    mock_opener.queue_response(
        200, {"object": "list", "data": [_render("rnd_3")], "has_more": False, "next_cursor": None}
    )

    page = client.renders.list(limit=1)
    ids = [r.id for r in page]  # `for x in page` auto-paginates
    assert ids == ["rnd_1", "rnd_2", "rnd_3"]
    assert len(mock_opener.calls) == 3


def test_iter_pages_yields_page_objects(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {"object": "list", "data": [_render("rnd_1")], "has_more": True, "next_cursor": "cursor_1"},
    )
    mock_opener.queue_response(
        200, {"object": "list", "data": [_render("rnd_2")], "has_more": False, "next_cursor": None}
    )

    page = client.renders.list(limit=1)
    pages = list(page.iter_pages())
    assert len(pages) == 2
    assert [r.id for r in pages[0].data] == ["rnd_1"]
    assert [r.id for r in pages[1].data] == ["rnd_2"]


def test_unpaginated_endpoints_return_a_plain_list(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"id": "con_1", "object": "connection", "provider": "google"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    connections = client.connections.list()
    assert isinstance(connections, list)
    assert connections[0].id == "con_1"
