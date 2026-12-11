from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_create_sends_csv_and_file_name(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        201, {"id": "bulk_1", "object": "bulk_job", "file_name": "rows.csv", "total_records": 2}
    )
    job = client.bulk_jobs.create(file_name="rows.csv", csv="a,b\n1,2\n3,4", template_id="tpl_1")
    assert mock_opener.calls[0].json_body == {
        "file_name": "rows.csv",
        "csv": "a,b\n1,2\n3,4",
        "template_id": "tpl_1",
    }
    assert job.total_records == 2


def test_update_status(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "bulk_1", "object": "bulk_job", "status": "stopped"})
    job = client.bulk_jobs.update("bulk_1", status="stopped")
    assert mock_opener.calls[0].json_body == {"status": "stopped"}
    assert job.status == "stopped"


def test_complete(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "bulk_1", "object": "bulk_job", "status": "complete"})
    client.bulk_jobs.complete("bulk_1")
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/bulk-jobs/bulk_1/complete"


def test_delete(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(204, body=None)
    client.bulk_jobs.delete("bulk_1")
    assert mock_opener.calls[0].method == "DELETE"


def test_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "object": "list",
            "data": [{"id": "bulk_1", "object": "bulk_job"}],
            "has_more": False,
            "next_cursor": None,
        },
    )
    page = client.bulk_jobs.list()
    assert page.data[0].id == "bulk_1"
