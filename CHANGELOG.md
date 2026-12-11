# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - Unreleased

### Added

- Initial release of the official Python SDK for the Scaluto API.
- Full endpoint coverage: Account (`me`, plan, usage, credits ledger, members,
  audit log), Renders, Documents, Files, Templates (+ versions, import,
  generate), Assets, Workflows (+ runs), Bulk jobs, Connections, Projects
  (+ analytics), Folders, Fonts, Events, Webhooks (+ deliveries).
- Cursor-based pagination with both manual (`page.get_next_page()`) and
  automatic (`for item in client.templates.list(): ...`) iteration.
- Blocking polling helpers (`create_and_poll`, `.poll(...)`) for renders,
  documents and workflow runs, with configurable interval/timeout.
- Idempotency-key support on the documented creating `POST`s.
- A typed error hierarchy rooted at `ScalutoError`, matching every documented
  error code.
- Webhook signature verification for both signing schemes (render webhooks
  signed with the API key; webhook-endpoint deliveries signed with a
  `whsec_...` secret, including secret-rotation grace windows).
- Zero runtime dependencies — the HTTP transport is built on
  `urllib.request` from the standard library.
