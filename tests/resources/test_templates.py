from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_create_sends_name_and_html_structure(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        201, {"id": "tpl_1", "object": "template", "name": "Launch", "width": 1200, "height": 630}
    )
    template = client.templates.create(name="Launch", html_structure="<html></html>")
    assert mock_opener.calls[0].json_body == {"name": "Launch", "html_structure": "<html></html>"}
    assert template.name == "Launch"


def test_retrieve_returns_template_detail_with_elements(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200,
        {
            "id": "tpl_1",
            "object": "template",
            "name": "Launch",
            "elements": [
                {
                    "name": "title",
                    "type": "text",
                    "label": "Title",
                    "default": "Hi",
                    "properties": ["text", "color"],
                }
            ],
            "elements_known": True,
            "pages": [{"id": "pg_1", "position": 0, "width": 1200, "height": 630, "visible": True}],
        },
    )
    detail = client.templates.retrieve("tpl_1")
    assert detail.elements_known is True
    assert detail.elements is not None and detail.elements[0].name == "title"
    assert detail.pages is not None and detail.pages[0].id == "pg_1"


def test_update_only_sends_changed_fields(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "tpl_1", "object": "template", "name": "New name"})
    client.templates.update("tpl_1", name="New name")
    assert mock_opener.calls[0].json_body == {"name": "New name"}
    assert mock_opener.calls[0].method == "PATCH"


def test_delete_sends_no_body(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(204, body=None)
    client.templates.delete("tpl_1")
    assert mock_opener.calls[0].method == "DELETE"
    assert mock_opener.calls[0].body is None


def test_list_with_substring_filter(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.templates.list(q="launch")
    assert "q=launch" in mock_opener.calls[0].url


def test_versions_sub_resource_lists_versions(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [
                {"id": "tpv_1", "object": "template_version", "version": 1, "status": "published"}
            ],
            "has_more": False,
            "next_cursor": None,
        },
    )
    page = client.templates.versions.list("tpl_1")
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/templates/tpl_1/versions"
    assert page.data[0].version == 1


def test_import_html_uses_the_import_path(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(201, {"id": "tpl_1", "object": "template", "name": "Imported"})
    client.templates.import_html(name="Imported", html_structure="<html></html>")
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/templates/import"


def test_generate_returns_a_draft_with_no_id(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "name": "AI banner",
            "doc": {"foo": "bar"},
            "width": 1200,
            "height": 630,
            "credits_used": 2,
        },
    )
    draft = client.templates.generate(description="A bright banner")
    assert draft.name == "AI banner"
    assert draft.doc == {"foo": "bar"}
    assert not hasattr(draft, "id")


def test_create_and_import_and_generate_support_idempotency_key(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(201, {"id": "tpl_1", "object": "template"})
    client.templates.create(name="x", idempotency_key="key-1")
    assert mock_opener.calls[0].header("Idempotency-Key") == "key-1"

    mock_opener.queue_response(201, {"id": "tpl_2", "object": "template"})
    client.templates.import_html(name="x", html_structure="<a></a>", idempotency_key="key-2")
    assert mock_opener.calls[1].header("Idempotency-Key") == "key-2"

    mock_opener.queue_response(200, {"name": "x", "doc": {}})
    client.templates.generate(description="x", idempotency_key="key-3")
    assert mock_opener.calls[2].header("Idempotency-Key") == "key-3"
