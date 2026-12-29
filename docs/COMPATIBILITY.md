# Compatibility

The v0.2.0 release adds support for loading and executing Plan v3. New assertions
are rejected in v2 plans. `validate --plan` checks supported plan formats offline.
See [PLANS.md](PLANS.md) and [v0.2 evidence](releases/v0.2.0-evidence.md) for current
qualification results.

The table records the public v0.1 qualification contract. See [VERSIONING.md](VERSIONING.md)
for the pre-1.0 package and schema versioning policy.

The receipt and inspection rows describe the current source.

| Area | Compatibility and qualification |
| --- | --- |
| Python | 3.12, 3.13, and 3.14; distribution metadata `>=3.12,<3.15` |
| Linux host | direct, `--revision`, and Docker isolation release-tested |
| Windows host | direct and `--revision` release-tested; Docker isolation not release-qualified |
| macOS host | not release-qualified for v0.1 |
| Plans | v1 load/digest supported; v2 loadable and executable |
| Receipts | v1–v5 loadable. New runs emit v5. |
| Inspect | Manifest-bound receipt v2–v5 bundles. Historical v2–v4 keep their original inspection contract. |
| Evidence manifest | schema v1 |
| CLI | stable exit codes, retained text output, machine-output schema v1 |

New runs from the current source emit receipt v5. It carries the v4 JSON fields with schema
version `5`. Read-only inspection also requires `receipt.txt` to be a regular file in the run
directory, with exact UTF-8 bytes from the v5 text renderer. A missing, unreadable, unsafe, or
mismatched text receipt produces an integrity warning and exit `3`. `verify` applies the same
inspection before reporting a trusted result.

Historical receipt v2–v4 bundles keep their original inspection contract. The JSON receipt,
manifest, and referenced artifacts suffice, regardless of whether `receipt.txt` exists. Manifest
schema v1 and machine-output schema v1 retain their formats. Clients handling both generations
may see `receipt_schema_version` values `4` and `5` in the same machine-output schema.

Upgrading DoneWitness does not rewrite old run directories. Supported historical receipts remain
readable, and durable evidence bundles should be retained independently of the installed package
version. Consumers should branch on receipt and CLI-output schema versions and ignore unknown
future machine-summary fields. Undocumented Python classes and internals are not a stable API;
pre-1.0 versions may change unsupported internals.

Docker Desktop/named-pipe support code remains present, but v0.1 CI does not release-qualify Docker
execution on Windows. “Not release-qualified” is a testing/support statement, not a claim that the
platform is broken.
