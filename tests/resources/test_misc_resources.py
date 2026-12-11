"""Smaller resources (folders, projects, events, fonts, connections.test,
account members/audit-log) that don't need their own dedicated module."""

from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_folders_retrieve_and_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "fld_1", "object": "folder", "name": "Ads"})
    folder = client.folders.retrieve("fld_1")
    assert folder.name == "Ads"

    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.folders.list(project_id="prj_1")
    assert "project_id=prj_1" in mock_opener.calls[1].url


def test_projects_retrieve_list_and_analytics(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "prj_1", "object": "project", "name": "Marketing"})
    project = client.projects.retrieve("prj_1")
    assert project.name == "Marketing"

    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.projects.list()

    mock_opener.queue_response(200, {"project": {"id": "prj_1"}, "days": 7})
    analytics = client.projects.analytics("prj_1", days=7)
    assert analytics.days == 7
    assert "days=7" in mock_opener.calls[2].url


def test_events_retrieve_and_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "evt_1", "object": "event", "type": "render.completed"})
    event = client.events.retrieve("evt_1")
    assert event.type == "render.completed"

    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.events.list(type=["render.completed", "workflow.*"])
    url = mock_opener.calls[1].url
    assert "type=render.completed" in url
    assert "type=workflow.%2A" in url or "type=workflow.*" in url


def test_fonts_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"family": "Inter", "category": "sans-serif"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    fonts = client.fonts.list()
    assert fonts[0].family == "Inter"


def test_connections_test(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"ok": True, "message": "Connected"})
    result = client.connections.test("con_1")
    assert result["ok"] is True


def test_account_members_and_audit_log(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"id": "mem_1", "object": "member", "email": "a@b.com", "role": "admin"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    members = client.account.list_members()
    assert members.data[0].email == "a@b.com"

    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"id": "aud_1", "object": "audit_event", "action": "template.updated"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    audit = client.account.list_audit_log()
    assert audit.data[0].action == "template.updated"
