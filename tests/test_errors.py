from __future__ import annotations

import socket
import urllib.error

import pytest

from scaluto import (
    APIConnectionError,
    APIConnectionTimeoutError,
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    InsufficientCreditsError,
    InternalServerError,
    InvalidRequestError,
    NotFoundError,
    PayloadTooLargeError,
    RateLimitError,
    Scaluto,
)

from .helpers.mock_transport import MockOpener


@pytest.mark.parametrize(
    "status,code,exc_class",
    [
        (400, "invalid_request", InvalidRequestError),
        (401, "unauthorized", AuthenticationError),
        (402, "insufficient_credits", InsufficientCreditsError),
        (403, "forbidden", ForbiddenError),
        (404, "not_found", NotFoundError),
        (409, "conflict", ConflictError),
        (413, "payload_too_large", PayloadTooLargeError),
        (429, "rate_limited", RateLimitError),
        (500, "internal_error", InternalServerError),
        (503, "render_failed", InternalServerError),
        (504, "render_failed", InternalServerError),
    ],
)
def test_error_code_maps_to_the_right_exception_class(
    client: Scaluto, mock_opener: MockOpener, status: int, code: str, exc_class: type
) -> None:
    mock_opener.queue_http_error(
        status, {"error": {"code": code, "message": "nope", "request_id": "req_1"}}
    )
    with pytest.raises(exc_class) as exc_info:
        client.renders.retrieve("rnd_1")
    err = exc_info.value
    assert err.status == status
    assert err.code == code
    assert err.request_id == "req_1"
    assert err.message == "nope"


def test_unknown_error_code_still_maps_by_http_status(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    """Per the compatibility promise: an unrecognized `code` still gets the
    exception class matching its HTTP status, with the raw code preserved."""
    mock_opener.queue_http_error(404, {"error": {"code": "something_brand_new", "message": "?"}})
    with pytest.raises(NotFoundError) as exc_info:
        client.renders.retrieve("rnd_1")
    assert exc_info.value.code == "something_brand_new"


def test_param_is_surfaced_on_validation_errors(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_http_error(
        400,
        {
            "error": {
                "code": "invalid_request",
                "message": "bad",
                "param": "modifications.title.font_size",
            }
        },
    )
    with pytest.raises(InvalidRequestError) as exc_info:
        client.renders.create(template_id=1)
    assert exc_info.value.param == "modifications.title.font_size"


def test_rate_limit_error_carries_retry_after(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_http_error(
        429,
        {"error": {"code": "rate_limited", "message": "slow down"}},
        headers={"Retry-After": "7"},
    )
    with pytest.raises(RateLimitError) as exc_info:
        client.renders.retrieve("rnd_1")
    assert exc_info.value.retry_after == 7.0


def test_error_with_no_body_falls_back_to_a_generic_message(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_http_error(500, body=None)
    with pytest.raises(InternalServerError) as exc_info:
        client.renders.retrieve("rnd_1")
    assert "500" in exc_info.value.message


def test_network_failure_raises_api_connection_error(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_error(urllib.error.URLError("connection refused"))
    with pytest.raises(APIConnectionError) as exc_info:
        client.renders.retrieve("rnd_1")
    assert not isinstance(exc_info.value, APIConnectionTimeoutError)


def test_timeout_raises_api_connection_timeout_error(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_error(socket.timeout("timed out"))
    with pytest.raises(APIConnectionTimeoutError):
        client.renders.retrieve("rnd_1")


def test_url_error_wrapping_a_timeout_is_still_a_timeout_error(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_error(urllib.error.URLError(socket.timeout("timed out")))
    with pytest.raises(APIConnectionTimeoutError):
        client.renders.retrieve("rnd_1")


def test_base_error_str_includes_useful_context() -> None:
    from scaluto import NotFoundError

    err = NotFoundError("nope", status=404, code="not_found", request_id="req_1")
    text = str(err)
    assert "nope" in text
    assert "404" in text
    assert "not_found" in text
