from __future__ import annotations

import pytest

from scaluto import Scaluto

from .helpers.mock_transport import MockOpener


def test_requires_an_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SCALUTO_API_KEY", raising=False)
    with pytest.raises(ValueError, match="Missing API key"):
        Scaluto()


def test_reads_api_key_from_env_var(
    monkeypatch: pytest.MonkeyPatch, mock_opener: MockOpener
) -> None:
    monkeypatch.setenv("SCALUTO_API_KEY", "scl_live_from_env")
    client = Scaluto(_opener=mock_opener)
    mock_opener.queue_response(200, {"object": "account"})
    client.account.me()
    assert mock_opener.calls[0].header("Authorization") == "Bearer scl_live_from_env"


def test_explicit_api_key_overrides_env_var(
    monkeypatch: pytest.MonkeyPatch, mock_opener: MockOpener
) -> None:
    monkeypatch.setenv("SCALUTO_API_KEY", "scl_live_from_env")
    client = Scaluto(api_key="scl_live_explicit", _opener=mock_opener)
    mock_opener.queue_response(200, {"object": "account"})
    client.account.me()
    assert mock_opener.calls[0].header("Authorization") == "Bearer scl_live_explicit"


def test_sends_bearer_auth_header(client: Scaluto, mock_opener: MockOpener) -> None:
    mock_opener.queue_response(200, {"object": "account"})
    client.account.me()
    call = mock_opener.calls[0]
    assert call.header("Authorization") == "Bearer scl_test_123"
    assert call.header("Accept") == "application/json"
    assert "scaluto-python/" in (call.header("User-Agent") or "")


def test_api_key_never_appears_in_repr_or_str(client: Scaluto) -> None:
    text = repr(client) + str(client) + repr(client._client) + str(client._client)
    assert "scl_test_123" not in text


def test_api_key_never_appears_in_raised_exception_text(
    client: Scaluto, mock_opener: MockOpener
) -> None:
    mock_opener.queue_http_error(401, {"error": {"code": "unauthorized", "message": "bad key"}})
    from scaluto import AuthenticationError

    with pytest.raises(AuthenticationError) as exc_info:
        client.account.me()
    assert "scl_test_123" not in str(exc_info.value)
    assert "scl_test_123" not in repr(exc_info.value)


def test_default_headers_are_sent(mock_opener: MockOpener) -> None:
    client = Scaluto(
        api_key="scl_test_123", default_headers={"X-My-App": "1.0"}, _opener=mock_opener
    )
    mock_opener.queue_response(200, {"object": "account"})
    client.account.me()
    assert mock_opener.calls[0].header("X-My-App") == "1.0"


def test_extra_headers_per_call_override_defaults(mock_opener: MockOpener) -> None:
    client = Scaluto(
        api_key="scl_test_123", default_headers={"X-My-App": "1.0"}, _opener=mock_opener
    )
    mock_opener.queue_response(200, {"object": "account"})
    client.account.me(extra_headers={"X-My-App": "2.0"})
    assert mock_opener.calls[0].header("X-My-App") == "2.0"


def test_context_manager(mock_opener: MockOpener) -> None:
    with Scaluto(api_key="scl_test_123", _opener=mock_opener) as client:
        mock_opener.queue_response(200, {"object": "account"})
        client.account.me()


def test_redact_headers_helper(client: Scaluto) -> None:
    redacted = client._client.redact_headers(
        {"Authorization": "Bearer secret", "Accept": "application/json"}
    )
    assert redacted["Authorization"] == "[REDACTED]"
    assert redacted["Accept"] == "application/json"
