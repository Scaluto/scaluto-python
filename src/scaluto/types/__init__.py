"""Typed representations of every schema in openapi/openapi.json.

``scaluto.types.generated`` is produced by ``scripts/generate_types.py`` and
should never be hand-edited (see CONTRIBUTING.md for the regeneration
workflow). This package re-exports everything from it, plus the small
hand-written ``ScalutoObject`` base class that gives every generated
dataclass its ``from_dict``/``to_dict``.
"""

from ._base import ScalutoObject
from .generated import *  # noqa: F401,F403
from .generated import __all__ as _generated_all

__all__ = ["ScalutoObject", *_generated_all]
