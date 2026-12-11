"""Webhook signature verification for both of Scaluto's signing schemes.

See docs/api.md in the backend repo (`#render-webhooks` and
`#delivery-and-signing`) for the full reference. In short:

* A **render webhook** (``output.webhook_url`` on ``POST /v1/renders`` or
  ``POST /v1/documents``) is signed with the API key that created the
  render — use :func:`verify_render_webhook_signature`.
* A **webhook endpoint** delivery (anything subscribed via
  ``POST /v1/webhooks``) is signed with that endpoint's own ``whsec_...``
  secret — use :func:`verify_webhook_endpoint_signature`. During a secret
  rotation's 24-hour grace window, the header carries a signature for
  *either* the old or the new secret; pass both and either is accepted.

Both schemes share the same header format:
``t=<unix seconds>,v1=<hex hmac-sha256>[,v1=<hex>]`` and the same signed
payload: ``"{t}.{raw_body}"``.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from collections.abc import Sequence
from typing import List, Union

DEFAULT_TOLERANCE_SECONDS = 300.0


class WebhookSignatureError(Exception):
    """Raised when a signature header is missing, malformed, stale, or does not match."""


def _parse_signature_header(header: str) -> tuple[float, List[str]]:
    timestamp: float | None = None
    signatures: List[str] = []

    for part in header.split(","):
        part = part.strip()
        if "=" not in part:
            continue
        key, _, value = part.partition("=")
        if key == "t" and value:
            try:
                timestamp = float(value)
            except ValueError:
                timestamp = None
        elif key == "v1" and value:
            signatures.append(value)

    if timestamp is None:
        raise WebhookSignatureError(
            f'Malformed X-Scaluto-Signature header: missing or invalid "t": {header!r}'
        )
    if not signatures:
        raise WebhookSignatureError(
            f'Malformed X-Scaluto-Signature header: no "v1" value: {header!r}'
        )

    return timestamp, signatures


def _safe_equal_hex(a: str, b: str) -> bool:
    try:
        return hmac.compare_digest(bytes.fromhex(a), bytes.fromhex(b))
    except ValueError:
        return False


def _raw_body_bytes(raw_body: Union[str, bytes]) -> bytes:
    return raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body


def _verify_against_secrets(
    raw_body: Union[str, bytes],
    signature_header: str,
    secrets: Sequence[Union[str, bytes]],
    tolerance_seconds: float,
) -> None:
    timestamp, signatures = _parse_signature_header(signature_header)

    age_seconds = abs(time.time() - timestamp)
    if age_seconds > tolerance_seconds:
        raise WebhookSignatureError(
            f"Signature timestamp is {age_seconds:.0f}s old, outside the "
            f"{tolerance_seconds:.0f}s tolerance"
        )

    body_bytes = _raw_body_bytes(raw_body)
    # The signed payload uses the timestamp exactly as it appeared in the
    # header (as text), not a re-formatted float, so an integer-looking
    # timestamp like "1732000000" round-trips byte-for-byte.
    t_text = signature_header.split("t=", 1)[1].split(",", 1)[0]
    signed_payload = f"{t_text}.".encode() + body_bytes

    for secret in secrets:
        secret_bytes = secret.encode("utf-8") if isinstance(secret, str) else secret
        expected = hmac.new(secret_bytes, signed_payload, hashlib.sha256).hexdigest()
        for signature in signatures:
            if _safe_equal_hex(signature, expected):
                return

    raise WebhookSignatureError("No signature matched the expected HMAC for any provided secret")


def verify_render_webhook_signature(
    raw_body: Union[str, bytes],
    signature_header: str,
    api_key: Union[str, bytes],
    *,
    tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
) -> None:
    """Verifies a **render webhook** delivery.

    (``output.webhook_url`` on ``POST /v1/renders`` or
    ``POST /v1/documents``) — signed with the API key that created the
    render, per docs/api.md#render-webhooks.

    :param raw_body: The *exact*, unparsed request body bytes/string your
        server received — not ``json.loads``'d and re-serialized, since
        re-serialization can change whitespace and byte-for-byte break the
        signature.
    :param signature_header: The ``X-Scaluto-Signature`` header value.
    :param api_key: The API key that created the render (you already hold it).
    :raises WebhookSignatureError: if the signature is missing, malformed,
        stale, or does not match.
    """
    _verify_against_secrets(raw_body, signature_header, [api_key], tolerance_seconds)


def verify_webhook_endpoint_signature(
    raw_body: Union[str, bytes],
    signature_header: str,
    secret: Union[str, bytes, Sequence[Union[str, bytes]]],
    *,
    tolerance_seconds: float = DEFAULT_TOLERANCE_SECONDS,
) -> None:
    """Verifies an **event delivery** sent to a webhook endpoint you created with
    ``POST /v1/webhooks`` — signed with that endpoint's own ``whsec_...``
    secret, per docs/api.md#delivery-and-signing.

    During the 24-hour grace window after :meth:`scaluto.resources.webhooks.Webhooks.rotate_secret`,
    pass both the old and new secret; the header may carry a signature for
    either one, and this accepts a match against any secret you provide.

    :param raw_body: The exact, unparsed request body your server received.
    :param signature_header: The ``X-Scaluto-Signature`` header value.
    :param secret: The endpoint's ``whsec_...`` secret, or a list of secrets
        (current + outgoing, during rotation).
    :raises WebhookSignatureError: if the signature is missing, malformed,
        stale, or matches none of the given secrets.
    """
    secrets = [secret] if isinstance(secret, (str, bytes)) else list(secret)
    _verify_against_secrets(raw_body, signature_header, secrets, tolerance_seconds)
