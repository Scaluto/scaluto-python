"""Authorization must never follow a redirect to a different host."""

from __future__ import annotations

import io
import urllib.error
from email.message import Message

from scaluto import Scaluto

from .helpers.mock_transport import MockOpener


def _redirect_error(location: str) -> urllib.error.HTTPError:
    headers = Message()
    headers["Location"] = location
    return urllib.error.HTTPError(
        "https://api.scaluto.com/v1/x", 302, "Found", headers, io.BytesIO(b"")
    )


def test_same_host_redirect_keeps_the_authorization_header(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_error(_redirect_error("https://api.scaluto.com/v1/elsewhere"))
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "completed"})

    render = client.renders.retrieve("rnd_1")
    assert render.status == "completed"
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/renders/rnd_1"
    assert mock_opener.calls[1].url == "https://api.scaluto.com/v1/elsewhere"
    assert mock_opener.calls[1].header("Authorization") == "Bearer scl_test_123"


def test_cross_host_redirect_drops_the_authorization_header(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_error(_redirect_error("https://cdn.example.com/files/abc"))
    mock_opener.queue_response(200, body=b"\x89PNG", headers={"Content-Type": "image/png"})

    file = client.files.retrieve("rnd_1", "sig_abc")
    assert file.data == b"\x89PNG"
    assert mock_opener.calls[1].url == "https://cdn.example.com/files/abc"
    assert mock_opener.calls[1].header("Authorization") is None


def test_cross_host_redirect_drops_the_x_api_key_header_too(mock_opener: MockOpener) -> None:
    client = Scaluto(
        api_key="scl_test_123", default_headers={"X-Api-Key": "scl_test_123"}, _opener=mock_opener
    )
    mock_opener.queue_error(_redirect_error("https://cdn.example.com/files/abc"))
    mock_opener.queue_response(200, body=b"data")
    client.files.retrieve("rnd_1", "sig_abc")
    assert mock_opener.calls[1].header("X-Api-Key") is None
