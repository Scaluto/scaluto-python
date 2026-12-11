# Contributing

## Development setup

```bash
git clone https://github.com/Scaluto/scaluto-python.git
cd scaluto-python
python -m venv .venv
source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -e ".[dev]"
```

Common tasks:

```bash
pytest                       # run the test suite (mocked HTTP; no network, no real credentials)
pytest --cov=scaluto         # ... with coverage
ruff format src tests scripts examples   # format
ruff check src tests scripts examples    # lint
mypy                          # typecheck (src/scaluto only; see pyproject.toml)
python -m build                          # build sdist + wheel (requires the `build` package)
```

## Project layout

```
src/scaluto/
  client.py            # the Scaluto class — construction, resource wiring
  _base_client.py       # HTTP transport: auth, retries, redirects, (de)serialization
  _exceptions.py         # ScalutoError and its subclasses
  _pagination.py         # Page[T] — manual + automatic cursor pagination
  _polling.py            # the blocking poll() loop used by create_and_poll etc.
  _multipart.py           # the multipart/form-data encoder used by assets.create
  _request_options.py      # shared per-call option dataclasses
  _resource.py              # APIResource base class
  _utils.py                  # small shared helpers (compact(), path_segment(), ...)
  resources/                 # one module per API resource (renders.py, templates.py, ...)
  webhooks/
    signature.py              # the two webhook signature-verification schemes
  types/
    generated.py                # generated dataclasses — see below; do not hand-edit
    _base.py                     # ScalutoObject.from_dict/to_dict (hand-written)

openapi/openapi.json    # vendored copy of the backend's OpenAPI 3.1 spec
scripts/
  generate_types.py      # regenerates src/scaluto/types/generated.py from the spec
  check_spec_sync.py       # checks the vendored spec against the backend repo's copy
tests/                      # pytest, mirrors src/scaluto/
examples/                     # runnable, self-contained usage examples
```

This mirrors the sibling [Node.js SDK](https://github.com/Scaluto/scaluto-nodejs)'s
architecture, reimplemented idiomatically for Python rather than
transliterated: generated types are kept strictly separate from hand-written
transport/error/pagination/polling logic and the ergonomic, resource-shaped
public API (`client.renders.create(...)`, not a generic
`client.request(...)`).

## Why no HTTP dependency

This SDK has zero runtime dependencies. The transport
(`src/scaluto/_base_client.py`) is built on `urllib.request` from the
standard library — a synchronous SDK doesn't need more than that to do auth
headers, JSON (de)serialization, timeouts, a conservative retry policy, and
a `multipart/form-data` upload (`src/scaluto/_multipart.py`) correctly.

Deliberately out of scope for `0.x`: an `asyncio`-based client. A *good*
async story needs either a dependency (`httpx`, `aiohttp`) or a hand-rolled
`asyncio` HTTP implementation on top of raw streams — both are a much bigger
surface than this SDK's synchronous needs justify today, and every caller so
far has been a server-side script or web backend already happy to block on
a render. If that changes, an `AsyncScaluto` client alongside `Scaluto` is
the natural place to add it, taking on `httpx` at that point rather than
reinventing an HTTP/1.1 client — see the task constraints this was built
under for why zero dependencies was the bar for `0.x` specifically.

## Regenerating types from the spec

`src/scaluto/types/generated.py` is produced from `openapi/openapi.json` by
`scripts/generate_types.py`. **Never hand-edit it.**

```bash
python scripts/generate_types.py
ruff format src/scaluto/types/generated.py
git diff --stat src/scaluto/types/generated.py
```

(The generator's own output doesn't match `ruff format`'s exact spacing —
run the formatter once after regenerating, same as you would after any
other change.)

The generator is a small, purpose-built reader for exactly the subset of
JSON Schema this spec uses (`$ref`, `allOf`, `enum`, `const`, nullable via
`type: [T, "null"]`, arrays, objects, `additionalProperties`) — not a
general-purpose OpenAPI codegen tool. If the spec starts using
`oneOf`/`anyOf`/discriminators, extend `schema_to_type()` in that script
rather than reaching for a dependency. See the module docstring at the top
of `scripts/generate_types.py` for the simplifications it makes on purpose
(enums as open `str`, not `Literal`; anonymous nested objects as `Dict[str,
Any]`, not generated nested dataclasses) and why.

### Keeping the vendored spec in sync

```bash
SCALUTO_BACKEND_OPENAPI_PATH=../scaluto/docs/openapi.json python scripts/check_spec_sync.py
```

With no `SCALUTO_BACKEND_OPENAPI_PATH` set, it just prints the vendored
spec's version and a content hash so a maintainer can compare by hand
against the backend repo. `internal/openapi/openapi_test.go` in that repo
enforces that *its* copy matches the live routes — this script only checks
that our vendored copy matches the backend's, not that either matches
production.

When the spec changes:

1. `cp ../scaluto/docs/openapi.json openapi/openapi.json`
2. `python scripts/generate_types.py`
3. `git diff --stat src/scaluto/types/generated.py`
4. Review the diff; update any hand-written resource code the new/changed
   fields affect (new optional kwargs on the matching resource method, a new
   endpoint needing a new resource method, etc.).
5. Add a `CHANGELOG.md` entry and bump the version per semver (see below)
   before releasing.

## Code style

- `ruff format` for formatting, `ruff check` for linting, `mypy --strict`
  (scoped to `src/scaluto`, excluding the generated module) for types.
- Type hints everywhere in hand-written code. Public methods take explicit,
  documented keyword arguments rather than an untyped `**kwargs` or a single
  opaque "params" dict, mirroring the API's own field names (snake_case
  throughout — conveniently, the API already uses snake_case, so no casing
  translation is needed between field names and Python).
- `id`, `format`, `type` etc. are used as parameter names where they match
  the API's vocabulary; this intentionally shadows the Python builtins of
  the same name within that function's scope (see `pyproject.toml`'s ruff
  `ignore` for `A002`/`A003` and the comment there).

## Tests

`pytest`, with every HTTP call mocked (`tests/helpers/mock_transport.py`) —
the suite never makes a real network call and needs no real API key. Run
it with:

```bash
pytest
```

When adding a resource method or endpoint, add or extend the matching test
module under `tests/resources/`; when changing transport-level behavior
(retries, redirects, errors, pagination, polling), add tests under `tests/`
directly rather than only in a resource test.

## Versioning and releases

This project follows [Semantic Versioning](https://semver.org/). Update
`CHANGELOG.md` (Keep a Changelog format) and `src/scaluto/_version.py` (the
single source of truth `pyproject.toml` reads its version from) together as
part of the PR that should ship in the next release.

**Releases are never automated from every merge to `main`.** Publishing to
PyPI only happens via `.github/workflows/release.yml`, which triggers
exclusively on a published GitHub Release or a manual
`workflow_dispatch` — never on push or merge. A maintainer must explicitly
cut a GitHub Release (tagging the commit that bumped the version) for
anything to reach PyPI. This is deliberate: merging a PR should never be
able to publish a package by itself.
