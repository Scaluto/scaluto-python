"""Blocking polling helper used by the render/document/workflow-run resources.

The Scaluto API's async jobs (a render in ``processing``, a document job, a
workflow run) are tracked by polling ``GET`` until the resource's own
``status`` field reaches a terminal value — there is no server-side
long-poll or websocket. This module provides one small, reusable loop for
that; each resource module supplies its own "is this terminal?" predicate
per the terminal states documented in docs/api.md.
"""

from __future__ import annotations

import time
from typing import Callable, Optional, TypeVar

from ._exceptions import APIConnectionTimeoutError

T = TypeVar("T")

DEFAULT_POLL_INTERVAL = 1.0
DEFAULT_POLL_TIMEOUT = 120.0


def poll(
    fetch_resource: Callable[[], T],
    is_done: Callable[[T], bool],
    *,
    interval: float = DEFAULT_POLL_INTERVAL,
    timeout: float = DEFAULT_POLL_TIMEOUT,
    sleep: Optional[Callable[[float], None]] = None,
) -> T:
    """Polls ``fetch_resource`` until ``is_done`` says it reached a terminal state.

    Backs off to a fixed ``interval`` between calls so a slow render doesn't
    turn into a request storm. Stops on the *first* terminal state, whether
    that means success or failure — callers check the resource's own
    ``status``/``error`` to tell those apart, same as checking it by hand
    would. Raises :class:`APIConnectionTimeoutError` if ``timeout`` seconds
    pass without reaching a terminal state.

    ``sleep`` is overridable for tests; defaults to :func:`time.sleep`.
    """
    sleep_fn = sleep or time.sleep
    deadline = time.monotonic() + timeout

    while True:
        resource = fetch_resource()
        if is_done(resource):
            return resource

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise APIConnectionTimeoutError(
                f"Polling timed out after {timeout}s without reaching a terminal state"
            )
        sleep_fn(min(interval, remaining))
