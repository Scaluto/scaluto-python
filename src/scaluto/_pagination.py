"""Cursor-based pagination, per docs/api.md#pagination.

Every list endpoint takes ``limit`` (default 25, max 100) and
``starting_after`` (the ``next_cursor`` of a previous page), and returns the
envelope ``{"object": "list", "data": [...], "has_more": bool,
"next_cursor": str | None}``.

A resource's ``.list(...)`` method returns a :class:`Page`, already fetched
(this SDK is synchronous, so there is no promise to await). A ``Page``
supports both styles of pagination:

* Manual: ``page.data`` for the current page's items, and
  ``page.get_next_page()`` to fetch the next one (or ``None`` when
  ``page.has_more`` is false).
* Automatic: iterate the page directly — ``for item in client.templates.list():
  ...`` — and it transparently fetches further pages, lazily, one at a time,
  as the loop asks for more. It never loads the whole collection into memory
  up front.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Callable, Dict, Generic, List, Optional, TypeVar

T = TypeVar("T")

#: The parameters a page-fetching callback accepts: whatever list params the
#: resource method was called with, plus (on every page after the first) an
#: updated ``starting_after``.
CursorParams = Dict[str, Any]


class Page(Generic[T]):
    """A single page of results that is also iterable across every later page."""

    def __init__(
        self,
        *,
        data: List[T],
        has_more: bool,
        next_cursor: Optional[str],
        fetch_page: Callable[[CursorParams], Page[T]],
        base_params: CursorParams,
    ) -> None:
        self.data: List[T] = data
        self.has_more: bool = has_more
        self.next_cursor: Optional[str] = next_cursor
        self._fetch_page = fetch_page
        self._base_params = base_params

    def get_next_page(self) -> Optional[Page[T]]:
        """Fetches the next page, or ``None`` when :attr:`has_more` is false."""
        if not self.has_more or not self.next_cursor:
            return None
        params = dict(self._base_params)
        params["starting_after"] = self.next_cursor
        return self._fetch_page(params)

    def iter_pages(self) -> Iterator[Page[T]]:
        """Yields this page, then every subsequent page, lazily."""
        page: Optional[Page[T]] = self
        while page is not None:
            yield page
            page = page.get_next_page()

    def __iter__(self) -> Iterator[T]:
        for page in self.iter_pages():
            yield from page.data

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return (
            f"Page(data={self.data!r}, has_more={self.has_more!r}, "
            f"next_cursor={self.next_cursor!r})"
        )


def paginate(
    fetch_raw_page: Callable[[CursorParams], Dict[str, Any]],
    item_factory: Callable[[Dict[str, Any]], T],
    params: CursorParams,
) -> Page[T]:
    """The one-liner every resource's ``list()`` method delegates to.

    ``fetch_raw_page`` issues the ``GET`` for a given set of cursor params
    and returns the raw ``{"data": [...], "has_more": ..., "next_cursor":
    ...}`` envelope; ``item_factory`` converts each raw item into the typed
    object the resource returns.
    """

    def fetch_page(p: CursorParams) -> Page[T]:
        envelope = fetch_raw_page(p)
        items = [item_factory(raw) for raw in envelope.get("data", [])]
        return Page(
            data=items,
            has_more=bool(envelope.get("has_more", False)),
            next_cursor=envelope.get("next_cursor"),
            fetch_page=fetch_page,
            base_params=p,
        )

    return fetch_page(params)
