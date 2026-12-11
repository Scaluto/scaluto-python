from __future__ import annotations

import hashlib
import hmac
import time

import pytest

from scaluto import (
    WebhookSignatureError,
    verify_render_webhook_signature,
    verify_webhook_endpoint_signature,
)

RAW_BODY = '{"id":"rnd_1","object":"render","status":"completed"}'


def _sign(secret: str, timestamp: int, body: str) -> str:
    payload = f"{timestamp}.{body}".encode()
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def _header(secrets, timestamp=None, body=RAW_BODY):  # type: ignore[no-untyped-def]
    ts = timestamp if timestamp is not None else int(time.time())
    if isinstance(secrets, str):
        secrets = [secrets]
    sigs = ",".join(f"v1={_sign(s, ts, body)}" for s in secrets)
    return f"t={ts},{sigs}"


# -- render webhooks (signed with the API key) --------------------------------


def test_render_webhook_valid_signature_passes() -> None:
    api_key = "scl_live_abc123"
    header = _header(api_key)
    verify_render_webhook_signature(RAW_BODY, header, api_key)  # should not raise


def test_render_webhook_tampered_body_fails() -> None:
    api_key = "scl_live_abc123"
    header = _header(api_key)
    with pytest.raises(WebhookSignatureError):
        verify_render_webhook_signature(RAW_BODY + "x", header, api_key)


def test_render_webhook_wrong_key_fails() -> None:
    header = _header("scl_live_abc123")
    with pytest.raises(WebhookSignatureError):
        verify_render_webhook_signature(RAW_BODY, header, "scl_live_different")


def test_render_webhook_stale_timestamp_fails() -> None:
    api_key = "scl_live_abc123"
    stale_ts = int(time.time()) - 10_000
    header = _header(api_key, timestamp=stale_ts)
    with pytest.raises(WebhookSignatureError, match="tolerance"):
        verify_render_webhook_signature(RAW_BODY, header, api_key)


def test_render_webhook_custom_tolerance() -> None:
    api_key = "scl_live_abc123"
    ts = int(time.time()) - 400
    header = _header(api_key, timestamp=ts)
    # Outside the default 300s tolerance...
    with pytest.raises(WebhookSignatureError):
        verify_render_webhook_signature(RAW_BODY, header, api_key)
    # ...but fine with a wider one.
    verify_render_webhook_signature(RAW_BODY, header, api_key, tolerance_seconds=1000)


def test_render_webhook_malformed_header_missing_timestamp() -> None:
    with pytest.raises(WebhookSignatureError, match='"t"'):
        verify_render_webhook_signature(RAW_BODY, "v1=deadbeef", "key")


def test_render_webhook_malformed_header_missing_signature() -> None:
    with pytest.raises(WebhookSignatureError, match='"v1"'):
        verify_render_webhook_signature(RAW_BODY, f"t={int(time.time())}", "key")


def test_render_webhook_accepts_bytes_body() -> None:
    api_key = "scl_live_abc123"
    header = _header(api_key)
    verify_render_webhook_signature(RAW_BODY.encode("utf-8"), header, api_key)


# -- webhook endpoint deliveries (signed with whsec_... secret) ---------------


def test_endpoint_delivery_valid_signature_passes() -> None:
    secret = "whsec_abc123"
    header = _header(secret)
    verify_webhook_endpoint_signature(RAW_BODY, header, secret)


def test_endpoint_delivery_tampered_body_fails() -> None:
    secret = "whsec_abc123"
    header = _header(secret)
    with pytest.raises(WebhookSignatureError):
        verify_webhook_endpoint_signature(RAW_BODY + "x", header, secret)


def test_endpoint_delivery_wrong_secret_fails() -> None:
    header = _header("whsec_abc123")
    with pytest.raises(WebhookSignatureError):
        verify_webhook_endpoint_signature(RAW_BODY, header, "whsec_different")


def test_endpoint_delivery_stale_timestamp_fails() -> None:
    secret = "whsec_abc123"
    stale_ts = int(time.time()) - 10_000
    header = _header(secret, timestamp=stale_ts)
    with pytest.raises(WebhookSignatureError):
        verify_webhook_endpoint_signature(RAW_BODY, header, secret)


def test_secret_rotation_grace_window_accepts_either_secret() -> None:
    old_secret = "whsec_old"
    new_secret = "whsec_new"
    ts = int(time.time())

    # The header carries a v1 for both secrets during the 24h grace window.
    header = f"t={ts},v1={_sign(old_secret, ts, RAW_BODY)},v1={_sign(new_secret, ts, RAW_BODY)}"

    verify_webhook_endpoint_signature(RAW_BODY, header, [old_secret, new_secret])
    verify_webhook_endpoint_signature(RAW_BODY, header, [new_secret, old_secret])
    verify_webhook_endpoint_signature(RAW_BODY, header, old_secret)
    verify_webhook_endpoint_signature(RAW_BODY, header, new_secret)


def test_secret_rotation_single_signature_matches_either_provided_secret() -> None:
    """Even if only one v1 is present (rotation already past the grace window,
    or not rotating at all), passing [old, new] still verifies correctly."""
    new_secret = "whsec_new"
    old_secret = "whsec_old"
    header = _header(new_secret)
    verify_webhook_endpoint_signature(RAW_BODY, header, [old_secret, new_secret])


def test_neither_rotated_secret_matches_fails() -> None:
    header = _header("whsec_unrelated")
    with pytest.raises(WebhookSignatureError):
        verify_webhook_endpoint_signature(RAW_BODY, header, ["whsec_old", "whsec_new"])
