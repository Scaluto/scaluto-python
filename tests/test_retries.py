from __future__ import annotations

import pytest

from scaluto import InternalServerError, RateLimitError, Scaluto

from .helpers.mock_transport import MockOpener


@pytest.fixture(autouse=True)
def _no_real_sleeps(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retries back off with `time.sleep`; stub it out so these tests are instant."""
    monkeypatch.setattr("scaluto._base_client.time.sleep", lambda _seconds: None)


def test_get_is_retried_on_a_5xx_and_eventually_succeeds(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=2, _opener=mock_opener)
    mock_opener.queue_http_error(500, {"error": {"code": "internal_error", "message": "boom"}})
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "completed"})

    render = client.renders.retrieve("rnd_1")
    assert render.status == "completed"
    assert len(mock_opener.calls) == 2


def test_get_retries_are_capped_by_max_retries(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=1, _opener=mock_opener)
    mock_opener.queue_http_error(500, {"error": {"code": "internal_error", "message": "boom"}})
    mock_opener.queue_http_error(500, {"error": {"code": "internal_error", "message": "boom"}})

    with pytest.raises(InternalServerError):
        client.renders.retrieve("rnd_1")
    assert len(mock_opener.calls) == 2  # 1 initial + 1 retry, then it gives up


def test_post_without_idempotency_key_is_never_retried(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=3, _opener=mock_opener)
    mock_opener.queue_http_error(500, {"error": {"code": "internal_error", "message": "boom"}})

    with pytest.raises(InternalServerError):
        client.renders.create(template_id=12)
    assert len(mock_opener.calls) == 1  # no retry at all — would risk a duplicate render


def test_post_with_idempotency_key_is_retried(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=2, _opener=mock_opener)
    mock_opener.queue_http_error(503, {"error": {"code": "render_failed", "message": "try again"}})
    mock_opener.queue_response(201, {"id": "rnd_1", "object": "render", "status": "completed"})

    render = client.renders.create(template_id=12, idempotency_key="order-1")
    assert render.status == "completed"
    assert len(mock_opener.calls) == 2
    # Every retry of an idempotent write keeps sending the same key.
    for call in mock_opener.calls:
        assert call.header("Idempotency-Key") == "order-1"


def test_non_retryable_status_is_not_retried_even_for_a_get(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=3, _opener=mock_opener)
    mock_opener.queue_http_error(404, {"error": {"code": "not_found", "message": "nope"}})

    from scaluto import NotFoundError

    with pytest.raises(NotFoundError):
        client.renders.retrieve("rnd_1")
    assert len(mock_opener.calls) == 1


def test_retry_after_header_is_respected_on_429(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=1, _opener=mock_opener)
    mock_opener.queue_http_error(
        429,
        {"error": {"code": "rate_limited", "message": "slow down"}},
        headers={"Retry-After": "0"},
    )
    mock_opener.queue_response(200, {"id": "rnd_1", "object": "render", "status": "completed"})

    render = client.renders.retrieve("rnd_1")
    assert render.status == "completed"


def test_per_call_max_retries_overrides_the_client_default(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=5, _opener=mock_opener)
    mock_opener.queue_http_error(500, {"error": {"code": "internal_error", "message": "boom"}})

    with pytest.raises(InternalServerError):
        client.renders.retrieve("rnd_1", max_retries=0)
    assert len(mock_opener.calls) == 1


def test_idempotency_key_is_sent_only_when_requested(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", _opener=mock_opener)
    mock_opener.queue_response(201, {"id": "rnd_1", "object": "render", "status": "completed"})
    client.renders.create(template_id=12)
    assert mock_opener.calls[0].header("Idempotency-Key") is None


def test_idempotency_key_header_present_when_requested(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", _opener=mock_opener)
    mock_opener.queue_response(201, {"id": "rnd_1", "object": "render", "status": "completed"})
    client.renders.create(template_id=12, idempotency_key="my-key")
    assert mock_opener.calls[0].header("Idempotency-Key") == "my-key"


def test_rate_limit_error_class_used_when_retries_exhausted(mock_opener: MockOpener) -> None:
    client = Scaluto(api_key="scl_test_123", max_retries=0, _opener=mock_opener)
    mock_opener.queue_http_error(429, {"error": {"code": "rate_limited", "message": "slow down"}})
    with pytest.raises(RateLimitError):
        client.renders.retrieve("rnd_1")
