# Changelog

## [Unreleased]

### Added

- Document the native Hermes target, separate native and Agent Plugins v1 artifacts, and cross-platform command naming.
- Record the M9.1–M9.7 implementation milestones.
- Add reproducible native Hermes and Agent Plugins v1 builds with MCP schema synchronization.
- Add native skill and command registration with installation-only safeguards.
- Add Markdown, frontmatter, manifest and package validation with Node and Python unit tests.

### Fixed

- Align product-specification and agent-contract references with the files in `docs/`.
- Parse skill frontmatter with Hermes's safe YAML parser, preserve activation metadata during native registration, reject malformed portable manifest name/author fields, and include `LICENSE` in both distribution artifacts.
