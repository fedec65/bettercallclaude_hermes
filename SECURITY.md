# Security Policy

## Supported Versions

Only the latest release receives security fixes. Upgrade to the newest
[release](https://github.com/fedec65/bettercallclaude_hermes/releases) before
reporting an issue found in an older version.

## Reporting a Vulnerability

Please report vulnerabilities **privately**; do not open a public issue or
disclose details before a fix is available.

- Preferred: open a
  [private security advisory](https://github.com/fedec65/bettercallclaude_hermes/security/advisories/new)
  on this repository.
- If private reporting is unavailable, open a regular issue asking for a
  private channel and share details only after one is established.

Include the affected version, the reproduction steps, and the impact. Expect an
acknowledgement within a few days.

## Scope

In scope:

- The fail-closed privacy hook (`pre_tool_call`) and the
  `bcc_research_query` egress path, including any bypass that lets client
  identifying data reach an external endpoint.
- The MCP source allowlist and endpoint configuration handling.
- Matter-file handling (`bcc_matter_store`): unauthorised disclosure or
  tampering of local matter data.
- The release build and packaging scripts under `scripts/`.

Out of scope:

- Operator deployments, VPS configuration, and credentials supplied by the
  operator.
- Vulnerabilities in third-party MCP servers or legal-data providers — report
  those to the respective operator.
- Denial of service through oversized inputs to the local validation tooling.

## Coordination

Fixes are shipped in a patch release with an entry in
[`CHANGELOG.md`](CHANGELOG.md) and a credit in the advisory unless you prefer
to stay anonymous.
