"""The ``Assets`` resource: upload, retrieve, delete and list image assets.

Uploads are ``multipart/form-data`` (``POST /v1/assets``) — the only such
endpoint in the API; everywhere else is JSON.
"""

from __future__ import annotations

import json as _json
import mimetypes
import os
from collections.abc import Mapping
from typing import IO, Any, Dict, Optional, Union

from .._multipart import encode_multipart
from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Asset

#: The upload limit the API itself enforces (``413 payload_too_large`` beyond this).
MAX_ASSET_UPLOAD_BYTES = 10 * 1024 * 1024

#: What :meth:`Assets.create` accepts for ``file``: raw bytes, or an
#: already-open binary file object (e.g. from ``open(path, "rb")``).
UploadableFile = Union[bytes, "IO[bytes]"]


def _read_all(file: UploadableFile) -> bytes:
    if isinstance(file, bytes):
        return file
    data = file.read()
    if not isinstance(data, bytes):
        raise TypeError("file must be opened in binary mode (e.g. open(path, 'rb'))")
    return data


def _guess_filename(file: UploadableFile, filename: Optional[str]) -> str:
    if filename:
        return filename
    name = getattr(file, "name", None)
    if isinstance(name, str):
        return os.path.basename(name)
    return "upload"


def _guess_content_type(filename: str, content_type: Optional[str]) -> str:
    if content_type:
        return content_type
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"


class Assets(APIResource):
    def create(
        self,
        file: UploadableFile,
        *,
        filename: Optional[str] = None,
        content_type: Optional[str] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Asset:
        """Uploads an image asset. 10 MB limit (:data:`MAX_ASSET_UPLOAD_BYTES`);
        raises :class:`scaluto.PayloadTooLargeError` beyond that.

        ``file`` may be raw ``bytes`` or an open binary file object. The
        whole upload is held in memory either way — the API's own 10 MB cap
        makes that a deliberate, bounded choice rather than an oversight;
        there is no streaming multipart encoder in this SDK.
        """
        file_bytes = _read_all(file)
        resolved_filename = _guess_filename(file, filename)
        resolved_content_type = _guess_content_type(resolved_filename, content_type)

        fields: Dict[str, str] = {}
        if metadata:
            fields["metadata"] = _json.dumps(dict(metadata))
        if external_id:
            fields["external_id"] = external_id

        body, multipart_content_type = encode_multipart(
            fields=fields,
            file_field_name="file",
            filename=resolved_filename,
            content_type=resolved_content_type,
            file_bytes=file_bytes,
        )

        data: Dict[str, Any] = self._client.request(
            "POST",
            "/assets",
            multipart_body=(body, multipart_content_type),
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Asset.from_dict(data)

    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Asset:
        """Retrieves an asset, with a freshly presigned ``url`` (it changes on
        every call; don't cache it past the request)."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/assets/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Asset.from_dict(data)

    def delete(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        """Deletes an asset."""
        self._client.request(
            "DELETE",
            f"/assets/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        external_id: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Asset]:
        """Lists assets."""
        params = compact(limit=limit, starting_after=starting_after, external_id=external_id)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/assets",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Asset.from_dict, params)
