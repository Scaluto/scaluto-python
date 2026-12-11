"""A minimal, dependency-free stand-in for ``urllib``'s opener, used across the
test suite so nothing ever touches the network.

Queue responses with ``.queue_response(...)``, or a network failure with
``.queue_error(...)``; inspect what was sent via ``.calls``.
"""

from __future__ import annotations

import io
import json as _json
import urllib.error
from dataclasses import dataclass
from email.message import Message
from typing import Any, Dict, List, Optional, Union


@dataclass
class RecordedCall:
    url: str
    method: str
    headers: Dict[str, str]
    body: Optional[bytes]

    @property
    def json_body(self) -> Any:
        if self.body is None:
            return None
        return _json.loads(self.body.decode("utf-8"))

    def header(self, name: str) -> Optional[str]:
        """Case-insensitive header lookup (matches HTTP semantics)."""
        lowered = name.lower()
        for key, value in self.headers.items():
            if key.lower() == lowered:
                return value
        return None


class _FakeResponse:
    def __init__(self, status: int, headers: Message, body: bytes) -> None:
        self.status = status
        self.headers = headers
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None


def _headers_message(headers: Optional[Dict[str, str]]) -> Message:
    message = Message()
    for key, value in (headers or {}).items():
        message[key] = value
    return message


@dataclass
class _QueuedResponse:
    status: int = 200
    body: Optional[Union[bytes, str, dict]] = None
    headers: Optional[Dict[str, str]] = None


@dataclass
class _QueuedError:
    exc: BaseException


class MockOpener:
    """Installed as ``BaseClient``'s ``opener`` (see ``_opener=`` on ``Scaluto``)."""

    def __init__(self) -> None:
        self._queue: List[Any] = []
        self.calls: List[RecordedCall] = []

    def queue_response(
        self,
        status: int = 200,
        body: Optional[Union[bytes, str, dict]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        self._queue.append(_QueuedResponse(status=status, body=body, headers=headers))

    def queue_error(self, exc: BaseException) -> None:
        self._queue.append(_QueuedError(exc=exc))

    def queue_http_error(
        self,
        status: int,
        body: Optional[dict] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        payload = _json.dumps(body).encode("utf-8") if body is not None else b""
        fp = io.BytesIO(payload)
        hdrs = _headers_message(headers)
        self._queue.append(
            _QueuedError(
                exc=urllib.error.HTTPError(
                    "https://api.scaluto.com/v1/x", status, "Error", hdrs, fp
                )
            )
        )

    # -- the OpenerDirector-compatible surface BaseClient actually calls --

    def open(self, request: Any, timeout: Optional[float] = None) -> _FakeResponse:
        body = request.data
        self.calls.append(
            RecordedCall(
                url=request.full_url,
                method=request.get_method(),
                headers=dict(request.headers),
                body=body,
            )
        )

        if not self._queue:
            raise AssertionError(
                f"No mock response queued for request: {request.get_method()} {request.full_url}"
            )

        next_item = self._queue.pop(0)
        if isinstance(next_item, _QueuedError):
            raise next_item.exc

        assert isinstance(next_item, _QueuedResponse)
        if isinstance(next_item.body, dict):
            payload = _json.dumps(next_item.body).encode("utf-8")
        elif isinstance(next_item.body, str):
            payload = next_item.body.encode("utf-8")
        elif isinstance(next_item.body, bytes):
            payload = next_item.body
        else:
            payload = b""

        headers = dict(next_item.headers or {})
        headers.setdefault("Content-Type", "application/json")
        return _FakeResponse(next_item.status, _headers_message(headers), payload)
