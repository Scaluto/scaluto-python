# Scaluto Python SDK

The official Python SDK for the [Scaluto API](https://scaluto.com/docs) — render
images from templates, manage templates and assets, run workflows and bulk
jobs, read usage and billing, and subscribe to webhooks.

```python
import os
from scaluto import Scaluto

client = Scaluto(api_key=os.environ["SCALUTO_API_KEY"])

render = client.renders.create(
    template_id=12,
    modifications={
        "title": {"text": "Launch day", "color": "#ffffff", "font_size": 64},
        "logo": {"image_url": "https://example.com/logo.png"},
    },
)
print(render.url)
```

## Contents

- [Installation](#installation)
- [Requirements](#requirements)
- [Authentication](#authentication)
- [Client configuration](#client-configuration)
- [Renders](#renders)
- [Documents (multi-page)](#documents-multi-page)
- [Templates](#templates)
- [Assets](#assets)
- [Workflows](#workflows)
- [Bulk jobs](#bulk-jobs)
- [Pagination](#pagination)
- [Polling async jobs](#polling-async-jobs)
- [Idempotency keys](#idempotency-keys)
- [Error handling](#error-handling)
- [Webhook signature verification](#webhook-signature-verification)
- [Other resources](#other-resources)
- [Generated types](#generated-types)
- [Docs](#docs)
- [Contributing](#contributing)
- [License](#license)
- [Support](#support)

## Installation

```bash
pip install scaluto
```

## Requirements

Python 3.9 or later. This SDK has **zero runtime dependencies** — the HTTP
transport is built entirely on `urllib.request` from the standard library.
See [CONTRIBUTING.md](CONTRIBUTING.md#why-no-http-dependency) for why.

## Authentication

Create an API key under **API keys** in the Scaluto app. A key belongs to one
workspace and, unless restricted, can call everything this SDK exposes for
that workspace — keep it on your server.

```python
from scaluto import Scaluto

# Explicit:
client = Scaluto(api_key="scl_live_...")

# Or via the SCALUTO_API_KEY environment variable:
client = Scaluto()
```

A missing key (neither passed nor in the environment) raises `ValueError`
immediately, before any request is made.

## Client configuration

```python
client = Scaluto(
    api_key="scl_live_...",
    base_url="https://api.scaluto.com/v1",  # point at API_BASE_URL if you self-host
    timeout=60.0,  # seconds; a sync render can itself wait up to 30s server-side
    max_retries=2,  # see "Retries" below
    default_headers={"X-My-App": "1.0"},
)
```

`Scaluto` is also a context manager:

```python
with Scaluto(api_key="scl_live_...") as client:
    client.renders.create(template_id=12)
```

### Retries

Only a `GET`, or a write sent with an explicit `idempotency_key`, is ever
retried automatically — retrying any other write by itself risks duplicating
it (a second render, a second asset upload, ...). Retried requests back off
using the server's `Retry-After` header when present, otherwise an
exponential backoff with jitter, and only for network errors or `429`/`5xx`
responses.

Every resource method also accepts per-call `timeout=`, `max_retries=` and
`extra_headers=` to override the client's defaults for that one call.

## Renders

```python
render = client.renders.create(
    template_id=12,  # the template's number (shown in the editor's API tab), or its UUID
    modifications={"title": {"text": "Launch day"}},
    output={"format": "png", "mode": "sync"},
    metadata={"order_id": "8841"},
    external_id="order-8841",
)
print(render.status, render.url)

render = client.renders.retrieve(render.id)
for render in client.renders.list(status="completed", limit=10):
    print(render.id, render.url)
```

A `sync` render (the default for stills/PDFs) waits up to 30 seconds and
returns the finished render. A `gif`, or `output={"mode": "async"}` /
`output={"webhook_url": ...}`, returns immediately with `status:
"processing"` — see [Polling async jobs](#polling-async-jobs).

## Documents (multi-page)

```python
document = client.documents.create_and_poll(
    template_id="tpl_8f2a...",
    output_modes=["pdf"],
)
print(document.status, document.outputs.pdf_url)
```

Document jobs are always asynchronous (there's no `sync` mode).

## Templates

```python
template = client.templates.create(
    name="Launch announcement",
    html_structure="<html>...</html>",
)

template = client.templates.import_html(
    name="Pasted from marketing",
    html_structure="<html>...</html>",
)

draft = client.templates.generate(description="A bright product launch banner")
# draft has no id yet — nothing is created until you save its `doc`:
saved = client.templates.create(name=draft.name, schema=draft.doc)

detail = client.templates.retrieve(template.id)
print(detail.elements, detail.elements_known)

for version in client.templates.versions.list(template.id):
    print(version.id, version.version, version.status)
```

> `templates.generate()` returns an **unsaved** `TemplateDraft` (its `doc`
> field, not `html_structure`) — nothing is created until you `POST` that
> `doc` yourself via `templates.create(...)`. Consult the current API
> response shape in `openapi/openapi.json` before wiring this into
> production; `doc` is an opaque editor document, not HTML.

Method is named `import_html`, not `import` — `import` is a Python keyword.

## Assets

```python
with open("logo.png", "rb") as f:
    asset = client.assets.create(f, external_id="brand-logo")

print(asset.url)  # freshly presigned; re-fetch via assets.retrieve(), don't cache

client.assets.delete(asset.id)
```

Use `asset://<id>` as an element's `image_url` in a render's `modifications`
to reference an uploaded asset. The upload limit is 10 MB
(`scaluto.MAX_ASSET_UPLOAD_BYTES`); the API returns `413` beyond that.

## Workflows

```python
workflow = client.workflows.create(
    name="Daily social card",
    template_id="tpl_8f2a...",
    trigger="schedule",
    schedule={"cron": "0 9 * * *"},
    timezone="UTC",
    destination_webhook_url="https://example.com/hooks/scaluto-workflow",
)

run = client.workflows.runs.trigger_and_poll(workflow.id, data={"headline": "Hello"})
print(run.status, run.render_id)

client.workflows.pause(workflow.id)
client.workflows.resume(workflow.id)
```

## Bulk jobs

```python
with open("rows.csv") as f:
    csv_text = f.read()

job = client.bulk_jobs.create(file_name="rows.csv", csv=csv_text, template_id="tpl_8f2a...")
print(job.total_records, job.status)

job = client.bulk_jobs.retrieve(job.id)
client.bulk_jobs.complete(job.id)
```

Bulk jobs are a tracking object on `/v1` today, not a one-call pipeline, and
downloading results isn't available via the API yet — see
[docs/api.md#not-in-the-api-yet](https://scaluto.com/docs) in the main docs.

## Pagination

Every list method returns a `Page[T]` — already fetched (this SDK is
synchronous). A page supports both manual and automatic pagination:

```python
# Automatic: iterates every page lazily, fetching more only as needed.
for template in client.templates.list(limit=50):
    print(template.name)

# Manual:
page = client.templates.list()
print(page.data)  # this page's items
page = page.get_next_page()  # None once page.has_more is False
```

A few endpoints the API does **not** paginate (`connections.list`,
`webhooks.list`, `fonts.list`, `account.get_usage`) return a plain `list`
instead of a `Page`.

## Polling async jobs

`renders.create`, `documents.create` and `workflows.runs.trigger` each have a
`create_and_poll` / `trigger_and_poll` counterpart that blocks until the
resource reaches a terminal state (or raises `APIConnectionTimeoutError`):

```python
render = client.renders.create_and_poll(
    template_id=12,
    output={"format": "gif"},
    poll_interval=1.0,  # seconds between polls
    poll_timeout=120.0,  # give up after this many seconds
)
if render.status == "failed":
    print(render.error)
```

Or poll by hand with `.poll(id, interval=..., timeout=...)` on `renders`,
`documents`, or `workflows.runs`.

## Idempotency keys

Pass `idempotency_key=` on any of the documented creating `POST`s —
`renders.create`, `documents.create`, `templates.create`,
`templates.import_html`, `templates.generate`, `assets.create`,
`workflows.create`, `bulk_jobs.create`:

```python
render = client.renders.create(template_id=12, idempotency_key="order-8841-render")
```

A retry with the same key and the same request body, within 24 hours,
replays the original response instead of doing the work again.

## Error handling

Every error this SDK raises is a `scaluto.ScalutoError`, matching the code
table in the API docs:

```python
from scaluto import (
    ScalutoError,
    AuthenticationError,
    ForbiddenError,
    InvalidRequestError,
    NotFoundError,
    ConflictError,
    InsufficientCreditsError,
    PayloadTooLargeError,
    RateLimitError,
    InternalServerError,
    APIConnectionError,
    APIConnectionTimeoutError,
)

try:
    client.renders.create(template_id=999999)
except NotFoundError as e:
    print(e.code, e.message, e.request_id)
except InsufficientCreditsError:
    print("Out of credits")
except RateLimitError as e:
    print(f"Rate limited; retry after {e.retry_after}s")
except ScalutoError as e:
    print("Some other API error:", e)
except APIConnectionError as e:
    print("Network/timeout error:", e)
```

(The 403 class is named `ForbiddenError`, not `PermissionError` — the latter
is a Python builtin, and shadowing it inside this package's own hierarchy
would be confusing.)

Your API key is never included in any exception message or logged by this
SDK.

## Webhook signature verification

Scaluto has **two distinct signing schemes** — use the matching verifier:

**Render webhooks** (`output.webhook_url` on a render or document) are
signed with the API key that created them:

```python
from scaluto import verify_render_webhook_signature, WebhookSignatureError

try:
    verify_render_webhook_signature(
        raw_body=request.data,  # the exact raw bytes/string your server received
        signature_header=request.headers["X-Scaluto-Signature"],
        api_key=os.environ["SCALUTO_API_KEY"],
    )
except WebhookSignatureError:
    return "invalid signature", 400
```

**Webhook endpoint** deliveries (subscribed via `client.webhooks.create`) are
signed with that endpoint's own `whsec_...` secret:

```python
from scaluto import verify_webhook_endpoint_signature

verify_webhook_endpoint_signature(
    raw_body=request.data,
    signature_header=request.headers["X-Scaluto-Signature"],
    secret=os.environ["SCALUTO_WEBHOOK_SECRET"],
)
```

During a secret rotation's 24-hour grace window, pass **both** the old and
new secret — either match is accepted:

```python
verify_webhook_endpoint_signature(
    raw_body=request.data,
    signature_header=request.headers["X-Scaluto-Signature"],
    secret=[os.environ["SCALUTO_WEBHOOK_SECRET_NEW"], os.environ["SCALUTO_WEBHOOK_SECRET_OLD"]],
)
```

Both verifiers use `hmac.compare_digest` (timing-safe comparison) and a
default 300-second tolerance against replay (`tolerance_seconds=` to
override).

## Other resources

```python
me = client.account.me()  # connection test; who/what workspace
plan = client.account.get_plan()
usage = client.account.get_usage(from_="2026-11-01", to="2026-11-30")
for entry in client.account.get_credits_ledger():
    print(entry.delta, entry.pool, entry.reason)

for connection in client.connections.list():
    print(client.connections.test(connection.id))

for project in client.projects.list():
    analytics = client.projects.analytics(project.id, days=30)

for folder in client.folders.list():
    print(folder.name)

for font in client.fonts.list():
    print(font.family, font.category)

for event in client.events.list(type=["render.completed"]):
    print(event.id, event.type)

endpoint = client.webhooks.create(url="https://example.com/hooks", events=["render.*"])
print(endpoint.secret)  # only present here and on rotate_secret — store it now
for delivery in client.webhooks.deliveries.list(endpoint.id):
    print(delivery.status)

file = client.files.retrieve(render_id, signature)  # rarely needed; render.url already works
```

## Generated types

Every object this API returns or accepts has a typed `dataclass` in
`scaluto.types`, generated from the vendored OpenAPI spec
(`openapi/openapi.json`) by `scripts/generate_types.py` — see
[CONTRIBUTING.md](CONTRIBUTING.md#regenerating-types-from-the-spec). You
don't need to import from `scaluto.types` directly; every resource method
already returns the right type (`client.renders.create(...)` returns a
`scaluto.types.Render`, etc.).

## Docs

Full API reference: <https://scaluto.com/docs>

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, project
layout, the spec-regeneration workflow, and the release process.

## License

[MIT](LICENSE) © Scaluto

## Support

- Issues / feature requests: <https://github.com/Scaluto/scaluto-python/issues>
- Email: <support@scaluto.com>
