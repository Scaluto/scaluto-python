"""Base class every resource namespace (``client.renders``, ``client.templates``, ...) extends."""

from __future__ import annotations

from ._base_client import BaseClient


class APIResource:
    def __init__(self, client: BaseClient) -> None:
        self._client = client
