"""The ``Templates`` resource: CRUD, versions, import and AI generation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

from .._base_client import BaseClient
from .._pagination import Page, paginate
from .._resource import APIResource
from .._utils import compact, path_segment
from ..types.generated import Template, TemplateDetail, TemplateDraft, TemplateVersion


class TemplateVersions(APIResource):
    """``GET /v1/templates/{id}/versions``."""

    def list(
        self,
        template_id: str,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[TemplateVersion]:
        """Lists a template's versions, newest first."""
        params = compact(limit=limit, starting_after=starting_after)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                f"/templates/{path_segment(template_id)}/versions",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, TemplateVersion.from_dict, params)


class Templates(APIResource):
    def __init__(self, client: BaseClient) -> None:
        super().__init__(client)
        self.versions = TemplateVersions(client)

    def create(
        self,
        *,
        name: str,
        html_structure: Optional[str] = None,
        schema: Optional[Dict[str, Any]] = None,
        pages: Optional[List[Dict[str, Any]]] = None,
        default_variables: Optional[Dict[str, Any]] = None,
        global_variables: Optional[Dict[str, Any]] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Template:
        """Creates a template.

        ``pages``, when non-empty, replaces ``html_structure``/``schema`` as
        the page source for a multi-page document. Most integrations are
        better served by :meth:`import_html` (or designing in the editor and
        reading the result) than hand-building ``html_structure`` here.
        """
        body = compact(
            name=name,
            html_structure=html_structure,
            schema=schema,
            pages=pages,
            default_variables=default_variables,
            global_variables=global_variables,
            metadata=dict(metadata) if metadata is not None else None,
            external_id=external_id,
        )
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/templates",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Template.from_dict(data)

    def retrieve(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> TemplateDetail:
        """Retrieves a template, with its elements (page 0 only) and full page list."""
        data: Dict[str, Any] = self._client.request(
            "GET",
            f"/templates/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return TemplateDetail.from_dict(data)

    def update(
        self,
        id: str,
        *,
        name: Optional[str] = None,
        html_structure: Optional[str] = None,
        schema: Optional[Dict[str, Any]] = None,
        pages: Optional[List[Dict[str, Any]]] = None,
        default_variables: Optional[Dict[str, Any]] = None,
        global_variables: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Template:
        """Updates a template. Any field left unset (``None``) is left unchanged."""
        body = compact(
            name=name,
            html_structure=html_structure,
            schema=schema,
            pages=pages,
            default_variables=default_variables,
            global_variables=global_variables,
            tags=tags,
            metadata=dict(metadata) if metadata is not None else None,
            external_id=external_id,
        )
        data: Dict[str, Any] = self._client.request(
            "PATCH",
            f"/templates/{path_segment(id)}",
            json_body=body,
            has_json_body=True,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Template.from_dict(data)

    def delete(
        self,
        id: str,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        """Deletes a template. ``409`` if it's in use somewhere that blocks deletion
        (e.g. an enabled workflow)."""
        self._client.request(
            "DELETE",
            f"/templates/{path_segment(id)}",
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )

    def list(
        self,
        *,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
        q: Optional[str] = None,
        external_id: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Page[Template]:
        """Lists templates. ``q`` is a substring match on name."""
        params = compact(limit=limit, starting_after=starting_after, q=q, external_id=external_id)

        def fetch_raw_page(p: Dict[str, Any]) -> Dict[str, Any]:
            data: Dict[str, Any] = self._client.request(
                "GET",
                "/templates",
                query=p,
                timeout=timeout,
                max_retries=max_retries,
                extra_headers=extra_headers,
            )
            return data

        return paginate(fetch_raw_page, Template.from_dict, params)

    def import_html(
        self,
        *,
        name: str,
        html_structure: str,
        width: Optional[int] = None,
        height: Optional[int] = None,
        metadata: Optional[Mapping[str, str]] = None,
        external_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> Template:
        """Saves a pasted HTML document as a new template (``POST /v1/templates/import``).

        Named ``import_html`` rather than ``import`` — ``import`` is a
        Python keyword and cannot be a method name.
        """
        body = compact(
            name=name,
            html_structure=html_structure,
            width=width,
            height=height,
            metadata=dict(metadata) if metadata is not None else None,
            external_id=external_id,
        )
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/templates/import",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return Template.from_dict(data)

    def generate(
        self,
        *,
        description: str,
        width: Optional[int] = None,
        height: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
    ) -> TemplateDraft:
        """Turns a written brief into an **unsaved** design draft
        (``POST /v1/templates/generate``).

        Costs credits; the result has no ``id`` — save it with
        :meth:`create` (its ``doc`` field as the new template's content) to
        keep it. Raises :class:`scaluto.InsufficientCreditsError` if your
        balance can't cover it.
        """
        body = compact(description=description, width=width, height=height)
        data: Dict[str, Any] = self._client.request(
            "POST",
            "/templates/generate",
            json_body=body,
            has_json_body=True,
            idempotency_key=idempotency_key,
            timeout=timeout,
            max_retries=max_retries,
            extra_headers=extra_headers,
        )
        return TemplateDraft.from_dict(data)
