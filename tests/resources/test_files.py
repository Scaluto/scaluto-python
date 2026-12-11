from __future__ import annotations

from scaluto import Scaluto

from ..helpers.mock_transport import MockOpener


def test_retrieve_returns_raw_bytes_and_content_type(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(200, body=b"\x89PNG\r\n", headers={"Content-Type": "image/png"})
    file = client.files.retrieve("rnd_1", "sig_abc")
    assert file.data == b"\x89PNG\r\n"
    assert file.content_type == "image/png"
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/files/rnd_1/sig_abc"
    # No Authorization needed for this public endpoint, but the SDK still
    # sends its usual headers — the API itself doesn't require a key here.
    assert mock_opener.calls[0].method == "GET"
