"""The ``Fonts`` resource: ``GET /v1/fonts``, not paginated."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

from .._resource import APIResource
from ..types.generated import Font


class Fonts(APIResource):
    def list(
        self,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> List[Font]:
        """Lists every font family a template's ``font_family`` modification may use."""
        envelope: Dict[str, Any] = self._client.request(
            "GET",
            "/fonts",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return [Font.from_dict(item) for item in envelope.get("data", [])]
