"""The Scaluto API client."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Optional

from ._base_client import BaseClient
from .resources import (
    Account,
    Assets,
    BulkJobs,
    Connections,
    Documents,
    Events,
    Files,
    Folders,
    Fonts,
    Projects,
    Renders,
    Templates,
    Webhooks,
    Workflows,
)

DEFAULT_BASE_URL = "https://api.scaluto.com/v1"
DEFAULT_TIMEOUT = 60.0
DEFAULT_MAX_RETRIES = 2


class Scaluto:
    """The Scaluto API client. One instance per API key; safe to share and
    reuse across requests and threads (it holds no per-request state, and
    issues each HTTP call independently).

    .. code-block:: python

        import os
        from scaluto import Scaluto

        client = Scaluto(api_key=os.environ["SCALUTO_API_KEY"])
        render = client.renders.create(template_id=12)

    Also usable as a context manager, which closes the underlying HTTP
    connection pool on exit::

        with Scaluto(api_key=...) as client:
            ...
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Optional[Mapping[str, str]] = None,
        _opener: object = None,
    ) -> None:
        """
        :param api_key: Your ``scl_live_...`` or ``scl_test_...`` API key.
            Defaults to the ``SCALUTO_API_KEY`` environment variable. Create
            keys under **API keys** in the app; a key belongs to one
            workspace.
        :param base_url: Defaults to ``https://api.scaluto.com/v1``. Point
            this at your ``API_BASE_URL`` if you self-host.
        :param timeout: Request timeout in seconds. Default 60 (a sync
            render can itself wait up to 30s server-side).
        :param max_retries: How many times to automatically retry a
            request. Default 2. Only ever applied to ``GET``\\ s, or to a
            write sent with an ``Idempotency-Key`` — retrying any other
            write automatically would risk duplicating it.
        :param default_headers: Extra headers sent on every request.
        :param _opener: Internal — overrides the underlying ``urllib``
            opener. Used by this SDK's own test suite to avoid real network
            I/O; not part of the public API and may change without notice.
        :raises ValueError: if no API key was passed or found in the
            environment.
        """
        resolved_key = api_key or os.environ.get("SCALUTO_API_KEY")
        if not resolved_key:
            raise ValueError(
                "Missing API key. Pass `api_key=...` to `Scaluto(...)`, or set the "
                "SCALUTO_API_KEY environment variable. Create a key under API keys "
                "in the Scaluto app."
            )

        self._client = BaseClient(
            api_key=resolved_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
            opener=_opener,
        )

        self.account = Account(self._client)
        self.renders = Renders(self._client)
        self.documents = Documents(self._client)
        self.templates = Templates(self._client)
        self.assets = Assets(self._client)
        self.workflows = Workflows(self._client)
        self.bulk_jobs = BulkJobs(self._client)
        self.connections = Connections(self._client)
        self.projects = Projects(self._client)
        self.folders = Folders(self._client)
        self.fonts = Fonts(self._client)
        self.events = Events(self._client)
        self.webhooks = Webhooks(self._client)
        self.files = Files(self._client)

    def close(self) -> None:
        """Closes the underlying HTTP opener. Optional — there is no persistent
        connection pool to leak, but this is here for symmetry with the
        context-manager protocol and other SDKs' clients."""
        self._client.close()

    def __enter__(self) -> Scaluto:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
