"""The error hierarchy this SDK raises.

Every failure the Scaluto API returns has the same JSON shape
(``{"error": {"code", "message", "param", "request_id"}}``, see
docs/api.md#errors in the backend repo) and maps to exactly one exception
class below, keyed off the HTTP status code. A network failure that never
got an HTTP response at all raises :class:`APIConnectionError` instead, which
never has a ``status`` or Scaluto ``code``.

Note on naming: unlike the sibling Node.js SDK, the 403 class here is named
``ForbiddenError`` rather than ``PermissionError`` — ``PermissionError`` is a
Python builtin (an ``OSError`` subclass) and shadowing it inside this
package's own exception hierarchy would be confusing for anyone catching
both. Everything else follows the same names.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional


class ScalutoError(Exception):
    """Base class for every error this SDK raises.

    :ivar status: The HTTP status code, when the error came from an HTTP
        response. ``None`` for a network/timeout failure.
    :ivar code: Scaluto's stable error code (e.g. ``"not_found"``), per
        docs/api.md#errors. ``None`` for a network/timeout failure.
    :ivar param: The request field at fault, e.g.
        ``"modifications.title.font_size"``, when there is one.
    :ivar request_id: Scaluto's request id, useful when contacting support.
    """

    def __init__(
        self,
        message: str,
        *,
        status: Optional[int] = None,
        code: Optional[str] = None,
        param: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.param = param
        self.request_id = request_id

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        bits = [self.message]
        if self.status is not None:
            bits.append(f"(status={self.status})")
        if self.code is not None:
            bits.append(f"(code={self.code!r})")
        if self.request_id is not None:
            bits.append(f"(request_id={self.request_id!r})")
        return " ".join(bits)


class AuthenticationError(ScalutoError):
    """401 ``unauthorized`` — the key is missing, wrong, or revoked."""


class ForbiddenError(ScalutoError):
    """403 ``forbidden`` — the key or role lacks the needed scope or permission."""


class InvalidRequestError(ScalutoError):
    """400 ``invalid_request`` — bad JSON, a missing field, an unsupported value."""


class NotFoundError(ScalutoError):
    """404 ``not_found``."""


class ConflictError(ScalutoError):
    """409 ``conflict``.

    A duplicate ``external_id``, an ``Idempotency-Key`` reused with a
    different body, a template with no approved version, a bulk job
    awaiting approval, or ``webhook_limit``.
    """


class InsufficientCreditsError(ScalutoError):
    """402 ``insufficient_credits`` — the workspace's balance is empty."""


class PayloadTooLargeError(ScalutoError):
    """413 ``payload_too_large``."""

    def __init__(self, message: str, *, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class RateLimitError(ScalutoError):
    """429 ``rate_limited``. ``retry_after`` is the ``Retry-After`` header, in seconds."""

    def __init__(self, message: str, *, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class InternalServerError(ScalutoError):
    """500 ``internal_error``, or 500/503/504 ``render_failed``.

    Something broke on Scaluto's side, or a render itself failed/timed out
    (never charged).
    """

    def __init__(self, message: str, *, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class APIConnectionError(ScalutoError):
    """A network failure — the request never got an HTTP response at all."""

    def __init__(self, message: str, *, cause: Optional[BaseException] = None) -> None:
        super().__init__(message)
        if cause is not None:
            self.__cause__ = cause


class APIConnectionTimeoutError(APIConnectionError):
    """The request was aborted because it exceeded its timeout."""


def _retry_after_seconds(headers: Optional[Mapping[str, str]]) -> Optional[float]:
    if not headers:
        return None
    value = headers.get("Retry-After") or headers.get("retry-after")
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def error_from_response(
    status: int,
    body: Optional[Mapping[str, Any]],
    headers: Optional[Mapping[str, str]] = None,
) -> ScalutoError:
    """Builds the right :class:`ScalutoError` subclass for an HTTP response.

    Per the status/code table in docs/api.md#errors. An unrecognized
    ``code`` still gets a correctly-typed error for its HTTP status, per the
    API's compatibility promise ("treat an unknown code as the generic
    failure its HTTP status describes") — the exact ``code`` string is
    preserved on the error either way.
    """
    body = body or {}
    message = body.get("message") or f"Request failed with status {status}"
    code = body.get("code")
    param = body.get("param")
    request_id = body.get("request_id")
    retry_after = _retry_after_seconds(headers)

    kwargs: dict[str, Any] = {
        "status": status,
        "code": code,
        "param": param,
        "request_id": request_id,
    }

    if status == 400:
        return InvalidRequestError(message, **kwargs)
    if status == 401:
        return AuthenticationError(message, **kwargs)
    if status == 402:
        return InsufficientCreditsError(message, **kwargs)
    if status == 403:
        return ForbiddenError(message, **kwargs)
    if status == 404:
        return NotFoundError(message, **kwargs)
    if status == 409:
        return ConflictError(message, **kwargs)
    if status == 413:
        return PayloadTooLargeError(message, retry_after=retry_after, **kwargs)
    if status == 429:
        return RateLimitError(message, retry_after=retry_after, **kwargs)
    if status >= 500:
        return InternalServerError(message, retry_after=retry_after, **kwargs)
    return ScalutoError(message, **kwargs)
