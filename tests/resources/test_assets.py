from __future__ import annotations

import io

from scaluto import Scaluto
from scaluto.resources.assets import MAX_ASSET_UPLOAD_BYTES

from ..helpers.mock_transport import MockOpener


def test_create_from_bytes_sends_a_multipart_body(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        201,
        {
            "id": "ast_1",
            "object": "asset",
            "name": "logo.png",
            "url": "https://x/logo.png",
            "content_type": "image/png",
            "size_bytes": 4,
        },
    )

    asset = client.assets.create(b"\x89PNG", filename="logo.png", external_id="brand-logo")

    call = mock_opener.calls[0]
    assert call.method == "POST"
    assert call.url == "https://api.scaluto.com/v1/assets"
    content_type = call.header("Content-Type")
    assert content_type is not None and content_type.startswith("multipart/form-data; boundary=")
    assert call.body is not None
    body_text = call.body.decode("latin-1")
    assert 'name="file"; filename="logo.png"' in body_text
    assert "Content-Type: image/png" in body_text
    assert 'name="external_id"' in body_text
    assert "brand-logo" in body_text
    assert asset.id == "ast_1"


def test_create_from_file_object_guesses_filename_and_content_type(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(201, {"id": "ast_1", "object": "asset", "name": "photo.jpg"})
    fileobj = io.BytesIO(b"fakejpegbytes")
    fileobj.name = "/tmp/photo.jpg"  # type: ignore[attr-defined]

    client.assets.create(fileobj)

    body_text = mock_opener.calls[0].body.decode("latin-1")  # type: ignore[union-attr]
    assert 'filename="photo.jpg"' in body_text
    assert "Content-Type: image/jpeg" in body_text


def test_create_sends_metadata_as_a_json_form_field(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(201, {"id": "ast_1", "object": "asset"})
    client.assets.create(b"data", filename="a.png", metadata={"campaign": "launch"})
    body_text = mock_opener.calls[0].body.decode("latin-1")  # type: ignore[union-attr]
    assert 'name="metadata"' in body_text
    assert '{"campaign": "launch"}' in body_text


def test_create_respects_idempotency_key(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(201, {"id": "ast_1", "object": "asset"})
    client.assets.create(b"data", filename="a.png", idempotency_key="upload-1")
    assert mock_opener.calls[0].header("Idempotency-Key") == "upload-1"


def test_retrieve_returns_a_freshly_presigned_asset(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_response(
        200, {"id": "ast_1", "object": "asset", "url": "https://x/presigned"}
    )
    asset = client.assets.retrieve("ast_1")
    assert asset.url == "https://x/presigned"
    assert mock_opener.calls[0].url == "https://api.scaluto.com/v1/assets/ast_1"


def test_delete(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(204, body=None)
    client.assets.delete("ast_1")
    assert mock_opener.calls[0].method == "DELETE"


def test_list(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(
        200, {"object": "list", "data": [], "has_more": False, "next_cursor": None}
    )
    client.assets.list(external_id="brand-logo")
    assert "external_id=brand-logo" in mock_opener.calls[0].url


def test_max_upload_bytes_constant_matches_documented_limit() -> None:
    assert MAX_ASSET_UPLOAD_BYTES == 10 * 1024 * 1024


def test_payload_too_large_is_raised_as_the_right_exception(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    from scaluto import PayloadTooLargeError

    mock_opener.queue_http_error(
        413, {"error": {"code": "payload_too_large", "message": "too big"}}
    )
    try:
        client.assets.create(b"x" * 10, filename="big.png")
    except PayloadTooLargeError as e:
        assert e.status == 413
    else:
        raise AssertionError("expected PayloadTooLargeError")
