from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_create_sends_output_modes(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(202, {"id": "doc_1", "object": "document_job", "status": "queued"})
    client.documents.create("tpl_1", ["images", "pdf"], pages=["pg_1"])
    body = mock_opener.calls[0].json_body
    assert body == {
        "template_id": "tpl_1",
        "pages": ["pg_1"],
        "output": {"modes": ["images", "pdf"]},
    }


def test_retry_hits_the_retry_path(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"id": "doc_1", "object": "document_job", "status": "running"})
    client.documents.retry("doc_1")
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/documents/doc_1/retry"
    assert mock_opener.calls[0].method == "POST"


def test_outputs_deserialize(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200,
        {
            "id": "doc_1",
            "object": "document_job",
            "status": "succeeded",
            "outputs": {"pdf_url": "https://x/doc.pdf", "images": ["https://x/1.png"]},
        },
    )
    document = client.documents.retrieve("doc_1")
    assert document.outputs is not None
    assert document.outputs.pdf_url == "https://x/doc.pdf"
    assert document.outputs.images == ["https://x/1.png"]
