"""Runtime support for the generated dataclasses in :mod:`scaluto.types.generated`.

Hand-written, unlike ``generated.py`` itself: this is the one place that
knows how to turn a raw JSON ``dict`` (as decoded from an API response) into
the right nested dataclass instances, tolerating fields the dataclass
doesn't know about yet — per the API's compatibility promise, a client must
ignore unknown fields rather than error on them.
"""

from __future__ import annotations

import dataclasses
from typing import (
    Any,
    Dict,
    Optional,
    Type,
    TypeVar,
    Union,
    get_args,
    get_origin,
    get_type_hints,
    overload,
)

T = TypeVar("T", bound="ScalutoObject")


class ScalutoObject:
    """Base class for every generated request/response dataclass."""

    # Two overloads so static type checkers see `X.from_dict(some_dict) -> X`
    # (not `Optional[X]`) at every real call site in this SDK — every one of
    # them passes an actual response dict, never a literal `None`. Only a
    # caller who explicitly passes `None` sees the `None` result reflected in
    # the type.
    @overload
    @classmethod
    def from_dict(cls: Type[T], data: None) -> None: ...

    @overload
    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T: ...

    @classmethod
    def from_dict(cls: Type[T], data: Optional[Dict[str, Any]]) -> Optional[T]:
        """Builds a ``cls`` instance from a raw JSON object, recursively.

        Unknown keys in ``data`` are ignored (forward compatibility); fields
        missing from ``data`` are left at their dataclass default (``None``
        for every generated field).
        """
        if data is None:
            return None
        hints = get_type_hints(cls)
        kwargs: Dict[str, Any] = {}
        for field in dataclasses.fields(cls):  # type: ignore[arg-type]
            if field.name not in data:
                continue
            kwargs[field.name] = _coerce(hints.get(field.name), data[field.name])
        return cls(**kwargs)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes back to a plain JSON-able ``dict``, dropping ``None`` fields."""
        result: Dict[str, Any] = _to_dict(self)
        return result


def _coerce(annotation: Any, value: Any) -> Any:
    if value is None or annotation is None:
        return value

    origin = get_origin(annotation)

    if origin is Union:
        args = [a for a in get_args(annotation) if a is not type(None)]
        return _coerce(args[0], value) if args else value

    if origin is list:
        (inner,) = get_args(annotation) or (Any,)
        if isinstance(value, list):
            return [_coerce(inner, item) for item in value]
        return value

    if origin is dict:
        return value  # Dict[str, Any]-shaped fields are left as plain dicts.

    if (
        isinstance(annotation, type)
        and dataclasses.is_dataclass(annotation)
        and isinstance(value, dict)
    ):
        return annotation.from_dict(value)  # type: ignore[attr-defined]

    return value


def _to_dict(obj: Any) -> Any:
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        result = {}
        for field in dataclasses.fields(obj):
            value = getattr(obj, field.name)
            if value is None:
                continue
            result[field.name] = _to_dict(value)
        return result
    if isinstance(obj, list):
        return [_to_dict(item) for item in obj]
    if isinstance(obj, dict):
        return {key: _to_dict(item) for key, item in obj.items()}
    return obj
