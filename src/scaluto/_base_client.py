"""The HTTP transport: auth, (de)serialization, timeouts, retries, redirects.

This is intentionally the *only* module that touches ``urllib`` — resource
classes never build requests by hand, they call :meth:`BaseClient.request`
or :meth:`BaseClient.request_binary`.

Design notes:

* **Zero dependencies.** Built on :mod:`urllib.request` from the standard
  library. See CONTRIBUTING.md for why this SDK doesn't take on ``httpx`` or
  ``requests``.
* **Conservative retries.** Only a ``GET``, or a write sent with an explicit
  ``Idempotency-Key``, is ever retried automatically — retrying any other
  write by itself risks duplicating it (a second render, a second asset,
  ...). This mirrors the sibling Node.js SDK's retry policy exactly.
* **The API key is never logged or included in an exception message.** It
  only ever appears in the ``Authorization`` header of the outgoing
  request.
* **Redirects never carry the ``Authorization`` header to a different
  host.** Automatic redirect-following is disabled on the underlying
  opener; redirects are followed by this module's own loop, which drops
  ``Authorization`` (and any other sensitive header) whenever the redirect
  target's host differs from the request's original host.
"""

from __future__ import annotations

import json as _json
import random
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlencode, urlsplit, urlunsplit

from ._exceptions import (
    APIConnectionError,
    APIConnectionTimeoutError,
    ScalutoError,
    error_from_response,
)
from ._version import __version__

_SENSITIVE_HEADERS = {"authorization", "x-api-key"}
_MAX_REDIRECTS = 5
_RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


class _NoAutoRedirect(urllib.request.HTTPRedirectHandler):
    """Disables urllib's automatic redirect-following.

    Redirects are instead handled by :meth:`BaseClient._send`, which decides
    per-hop whether the ``Authorization`` header may follow.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


def _build_query_string(query: Optional[Mapping[str, Any]]) -> str:
    if not query:
        return ""
    pairs = []
    for key, value in query.items():
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            for item in value:
                pairs.append((key, str(item)))
        elif isinstance(value, bool):
            pairs.append((key, "true" if value else "false"))
        else:
            pairs.append((key, str(value)))
    qs = urlencode(pairs)
    return f"?{qs}" if qs else ""


def _is_safe_to_retry(method: str, idempotency_key: Optional[str]) -> bool:
    """A ``GET`` is always safe; any other write only if it carried an idempotency key."""
    if method == "GET":
        return True
    return idempotency_key is not None


def _backoff_delay(attempt: int, retry_after_header: Optional[str]) -> float:
    if retry_after_header:
        try:
            seconds = float(retry_after_header)
            if seconds >= 0:
                return seconds
        except ValueError:
            pass
    base: float = min(0.5 * (2**attempt), 8.0)
    jitter: float = random.random() * base * 0.2
    return base + jitter


class RawResponse:
    """What :meth:`BaseClient.request`/``request_binary`` return."""

    __slots__ = ("status", "headers", "body")

    def __init__(self, status: int, headers: Mapping[str, str], body: bytes) -> None:
        self.status = status
        self.headers = headers
        self.body = body


class BaseClient:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        timeout: float,
        max_retries: int,
        default_headers: Optional[Mapping[str, str]] = None,
        opener: Optional[Any] = None,
    ) -> None:
        self._api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._default_headers = dict(default_headers or {})
        # `opener` is an injection point used by the test suite
        # (tests/helpers/mock_transport.py) to avoid any real network I/O; it
        # needs only an `.open(request, timeout=...)` method returning a
        # context-managed response with `.status`, `.headers.items()` and
        # `.read()`, matching `urllib.request.OpenerDirector.open`.
        self._opener = (
            opener if opener is not None else urllib.request.build_opener(_NoAutoRedirect())
        )

    # -- public API ---------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        json_body: Any = None,
        has_json_body: bool = False,
        multipart_body: Optional[Tuple[bytes, str]] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Any:
        """Issues a JSON-in/JSON-out request. Returns the parsed JSON body (or
        ``None`` for an empty 204/200 body)."""
        body_bytes: Optional[bytes] = None
        content_type: Optional[str] = None

        if multipart_body is not None:
            body_bytes, content_type = multipart_body
        elif has_json_body:
            body_bytes = _json.dumps(json_body).encode("utf-8")
            content_type = "application/json"

        response = self._send(
            method,
            path,
            query=query,
            body=body_bytes,
            content_type=content_type,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )

        if not response.body:
            return None
        return _json.loads(response.body.decode("utf-8"))

    def request_binary(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> RawResponse:
        """For the one endpoint that returns bytes, not JSON: ``GET /v1/files/{id}/{signature}``."""
        return self._send(
            method,
            path,
            query=query,
            body=None,
            content_type=None,
            idempotency_key=None,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )

    # -- internals ------------------------------------------------------

    def _build_headers(
        self,
        *,
        content_type: Optional[str],
        idempotency_key: Optional[str],
        extra_headers: Optional[Mapping[str, str]],
        host: str,
    ) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "User-Agent": f"scaluto-python/{__version__}",
        }
        headers.update(self._default_headers)
        if content_type:
            headers["Content-Type"] = content_type
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        if extra_headers:
            headers.update(extra_headers)
        return headers

    def _send(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]],
        body: Optional[bytes],
        content_type: Optional[str],
        idempotency_key: Optional[str],
        timeout: Optional[float],
        max_retries: Optional[int],
        extra_headers: Optional[Mapping[str, str]],
    ) -> RawResponse:
        effective_timeout = self.timeout if timeout is None else timeout
        effective_max_retries = self.max_retries if max_retries is None else max_retries
        url = f"{self.base_url}{path}{_build_query_string(query)}"

        last_error: Optional[ScalutoError] = None

        for attempt in range(effective_max_retries + 1):
            host = urlsplit(url).netloc
            headers = self._build_headers(
                content_type=content_type,
                idempotency_key=idempotency_key,
                extra_headers=extra_headers,
                host=host,
            )
            try:
                response = self._send_once(method, url, body, headers, effective_timeout)
                return response
            except urllib.error.HTTPError as exc:
                error_body = _safe_parse_error(exc)
                response_headers = dict(exc.headers.items()) if exc.headers else {}
                if (
                    attempt < effective_max_retries
                    and _is_safe_to_retry(method, idempotency_key)
                    and exc.code in _RETRYABLE_STATUSES
                ):
                    time.sleep(_backoff_delay(attempt, response_headers.get("Retry-After")))
                    continue
                raise error_from_response(exc.code, error_body, response_headers) from None
            except (urllib.error.URLError, socket.timeout, OSError) as exc:
                timed_out = isinstance(exc, socket.timeout) or _is_timeout_error(exc)
                connection_error: ScalutoError
                if timed_out:
                    connection_error = APIConnectionTimeoutError(
                        f"Request timed out after {effective_timeout}s", cause=exc
                    )
                else:
                    connection_error = APIConnectionError(f"Connection error: {exc}", cause=exc)

                last_error = connection_error
                if attempt < effective_max_retries and _is_safe_to_retry(method, idempotency_key):
                    time.sleep(_backoff_delay(attempt, None))
                    continue
                raise connection_error from exc

        # Unreachable in practice (the loop always returns or raises), but keeps
        # type checkers (and defensive callers) happy.
        raise last_error or APIConnectionError("Request failed for an unknown reason")

    def _send_once(
        self,
        method: str,
        url: str,
        body: Optional[bytes],
        headers: Dict[str, str],
        timeout: float,
    ) -> RawResponse:
        redirects_remaining = _MAX_REDIRECTS
        current_url = url
        current_headers = headers
        current_body = body

        while True:
            request = urllib.request.Request(
                current_url, data=current_body, headers=current_headers, method=method
            )
            try:
                with self._opener.open(request, timeout=timeout) as resp:
                    resp_body = resp.read()
                    resp_headers = dict(resp.headers.items())
                    return RawResponse(resp.status, resp_headers, resp_body)
            except urllib.error.HTTPError as exc:
                if (
                    exc.code in (301, 302, 303, 307, 308)
                    and exc.headers
                    and exc.headers.get("Location")
                ):
                    if redirects_remaining <= 0:
                        raise
                    redirects_remaining -= 1
                    new_url = _resolve_redirect(current_url, exc.headers["Location"])
                    current_headers = _headers_for_redirect(current_headers, current_url, new_url)
                    current_url = new_url
                    # 303 (and, conventionally, 301/302 from a POST) switch to GET.
                    if exc.code == 303 or (exc.code in (301, 302) and method == "POST"):
                        method = "GET"
                        current_body = None
                    continue
                raise

    def close(self) -> None:
        """A no-op: ``urllib.request`` opens and closes a connection per
        request rather than keeping a pool, so there is nothing to release
        here. Exists for symmetry with ``Scaluto``'s context-manager
        protocol and other SDKs' clients."""

    # -- redaction helper, exposed for tests/consumers building their own logging --

    def redact_headers(self, headers: Mapping[str, str]) -> Dict[str, str]:
        """Returns a copy of ``headers`` with sensitive values replaced by ``"[REDACTED]"``."""
        return {
            key: ("[REDACTED]" if key.lower() in _SENSITIVE_HEADERS else value)
            for key, value in headers.items()
        }


def _resolve_redirect(current_url: str, location: str) -> str:
    base = urlsplit(current_url)
    loc = urlsplit(location)
    if loc.scheme and loc.netloc:
        return location
    # Relative redirect: keep the current scheme/host.
    return urlunsplit((base.scheme, base.netloc, loc.path, loc.query, loc.fragment))


def _headers_for_redirect(headers: Dict[str, str], old_url: str, new_url: str) -> Dict[str, str]:
    old_host = urlsplit(old_url).netloc
    new_host = urlsplit(new_url).netloc
    if old_host == new_host:
        return dict(headers)
    # Cross-host redirect: never forward credentials to a different host.
    return {k: v for k, v in headers.items() if k.lower() not in _SENSITIVE_HEADERS}


def _is_timeout_error(exc: BaseException) -> bool:
    if isinstance(exc, socket.timeout):
        return True
    if isinstance(exc, urllib.error.URLError):
        return isinstance(exc.reason, (socket.timeout, TimeoutError))
    return isinstance(exc, TimeoutError)


def _safe_parse_error(exc: urllib.error.HTTPError) -> Optional[Dict[str, Any]]:
    try:
        raw = exc.read()
        if not raw:
            return None
        parsed = _json.loads(raw.decode("utf-8"))
        return parsed.get("error") if isinstance(parsed, dict) else None
    except Exception:
        return None
