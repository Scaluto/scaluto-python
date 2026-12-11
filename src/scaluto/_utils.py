"""Small internal helpers shared by resource modules."""

from __future__ import annotations

from typing import Any, Dict
from urllib.parse import quote


def compact(**kwargs: Any) -> Dict[str, Any]:
    """Drops keys whose value is ``None``, keeping everything else (including
    falsy-but-meaningful values like ``False``, ``0`` or ``""``).

    Used to build a JSON request body or query dict from a resource method's
    keyword arguments without sending fields the caller left unset.
    """
    return {key: value for key, value in kwargs.items() if value is not None}


def path_segment(value: Any) -> str:
    """URL-encodes a path segment (an object id, etc.)."""
    return quote(str(value), safe="")
