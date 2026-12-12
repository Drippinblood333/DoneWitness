# DoneWitness CLI reference

[![CI](https://github.com/Drippinblood333/DoneWitness/actions/workflows/ci.yml/badge.svg)](https://github.com/Drippinblood333/DoneWitness/actions/workflows/ci.yml)

> **Local CLI scope.** DoneWitness is an early CLI-first release
> for locally runnable web applications. It can run one complete local verification flow, record
> source provenance when Git is available, bind versioned receipts to persisted evidence, inspect
> an existing run for integrity mismatches, and optionally run an application through a controlled
> local Docker isolation baseline or from one disposable selected-revision Git worktree.

Licensed under [Apache-2.0](../LICENSE).

DoneWitness is a deterministic acceptance verifier for AI-written web software. It runs a frozen,
human-reviewed verification plan against the actual application and produces evidence-backed
`PASS`, `FAIL`, or `UNKNOWN` receipts. No judge model is required for its deterministic verdict
path.

DoneWitness evaluates frozen acceptance criteria with explicit Chromium checks. By default it
records browser observations and captures bounded application process logs when available.

Its guiding ideas are:

- **Do not trust “done.” Verify it.**
- **Execution over opinion.**
- **Evidence over confidence.**
- **Use `UNKNOWN` when the evidence cannot justify `PASS` or `FAIL`.**

## Development status

v0.1.0 includes:

- an installable Python 3.12–3.14 package;
- `donewitness --help` and `donewitness --version`; and
- strict validation of versioned JSON verification plans;
- deterministic plan digests; and
- the minimal `PASS`/`FAIL`/`UNKNOWN` domain aggregation rule; and
- deterministic JSON and plain-text proof receipts from validated fixture results; and
- headless Chromium execution of strict `navigate`, `fill`, `click`, and
  `assert_visible` procedures against a loopback HTTP(S) application; and
- bounded local evidence artifacts, a portable manifest, integrity verification, and an
  evidence-gated conversion from browser outcomes to `VerificationResult` objects; and
- a complete Plan v2 CLI flow with bounded application lifecycle, TCP readiness, real environment
  metadata, JSON/text receipts, deterministic exit codes, and direct-child cleanup; and
- receipt v2 with Playwright and read-only Git provenance metadata, an exact-byte evidence-manifest
  digest, post-snapshot plan-drift warnings, and read-only run-directory inspection; and
- an opt-in Docker isolation baseline with fixed filesystem, environment, privilege, network,
  resource, and cleanup controls, plus receipt v3 execution metadata for both direct and Docker
  runs; and
- optional local-revision verification in an exact detached disposable Git worktree, with caller
  state preservation, source-mutation detection, exact cleanup confirmation, and receipt v4 source
  selection and plan-source metadata.

The CLI executes the supplied application argv locally, without a shell, and gives every criterion a
fresh browser context. Artifacts live beneath a caller-supplied run directory using portable
relative paths. A browser outcome becomes conclusive only after its referenced evidence, including
the baseline browser observation, passes path, size, and SHA-256 checks.

Install the public distribution, then install Playwright-managed Chromium for browser verification:

```console
python -m pip install donewitness
python -m playwright install chromium
donewitness --version
```

On Linux, use `python -m playwright install --with-deps chromium` to install Chromium
and its system dependencies together.

The product is DoneWitness. Its PyPI distribution, Python import package, console command, and
`python -m` package name all use the single lowercase identity `donewitness`. The equivalent module
entry point is `python -m donewitness`.

For contributor/source installation, clone the repository and use:

```console
python -m pip install -e ".[dev]"
python -m playwright install chromium
```

## Clean-checkout demo

From PowerShell, after installation, run the maintained Plan v2 and standard-library sample app:

```console
donewitness verify `
  --plan examples/greeting.plan.json `
  --base-url http://127.0.0.1:8765 `
  --run-dir .donewitness/demo-run `
  --app-command python examples/greeting_app.py
```

For POSIX shells, replace the PowerShell backticks with `\`. `--app-command` consumes the remaining
argv and must be the final DoneWitness option. A custom port therefore looks like:

```console
donewitness verify --plan examples/greeting.plan.json --base-url http://127.0.0.1:9000 --run-dir .donewitness/demo-run-9000 --app-command python examples/greeting_app.py --port 9000
```

The successful demo prints paths to `receipt.txt`, `receipt.json`, and
`evidence-manifest.json`, then exits after terminating the sample application. The run directory
must be nonexistent or empty; DoneWitness never overwrites a prior run.

For automation, place `--output-format json` before the final `--app-command`. Stdout then contains
one compact JSON object for a finalized trustworthy bundle, while warnings remain on stderr:

```console
donewitness verify --plan examples/greeting.plan.json --base-url http://127.0.0.1:8765 --run-dir .donewitness/json-demo --output-format json --app-command python examples/greeting_app.py
```

The summary reports the verdict, completion state, exit code, receipt schema, and resolved receipt
and manifest paths. See the generic CI contract for safe handling of nonzero exits.

Direct execution (`--isolation none`) is the default and requires no Docker installation.
New runs from the current source emit receipt v5. Direct runs record
`execution.isolation_mode: "none"`. Without `--revision`, both direct and Docker runs
record `source_selection.mode: "current_worktree"`.

## Optional selected-revision verification

Use `--revision` before the final `--app-command` to verify one commit already present in the local
repository without switching or cleaning the caller worktree:

```console
donewitness verify \
  --plan examples/greeting.plan.json \
  --base-url http://127.0.0.1:8765 \
  --run-dir ../donewitness-runs/greeting-revision \
  --revision HEAD~1 \
  --app-command python examples/greeting_app.py --port 8765
```

DoneWitness resolves the selector once to a lowercase 40-character commit ID, rejects revisions
containing submodules/gitlinks, and creates a detached worktree under the system temporary
directory with checkout hooks redirected to an empty hooks directory. This necessarily creates a
temporary administrative worktree registration in the caller repository. Direct mode runs
the command in the writable worktree root. Docker mounts that root read-only at `/workspace`
and runs the command there. The plan is still loaded and frozen
from the original caller path before worktree creation, and the run directory must remain outside
the disposable source.

After application cleanup DoneWitness checks the disposable source, then attempts to remove
that exact worktree and confirm its removal before finalizing evidence and receipts. If the
source is dirty, its state is unknown, or cleanup is unconfirmed, `completed` is false.
A finalized run then exits `3` for `UNKNOWN` unless a criterion has `FAIL` (exit `1`).
Git is required only when `--revision` is supplied.
The Git adapter does not fetch, pull, clone, prune globally, or switch or reset the caller's
worktree. It preserves the caller's HEAD, index, staged changes, unstaged changes, and
untracked files. Direct execution still gives the app the caller's permissions, including
access outside the disposable directory. The local Git executable and local repository/user
configuration remain trusted: disabling hooks is not a sandbox for arbitrary filters or other Git
configuration, and DoneWitness does not manage Git LFS hydration.

## Optional Docker isolation baseline

Docker mode is explicit and requires Docker Engine server 28 or newer in Linux-container mode over
a local Unix socket or named pipe; remote Docker endpoints are rejected. The selected image must already exist locally; DoneWitness inspects it, records its concrete local
`sha256:` image ID, runs that ID with `--pull never`, and never pulls or builds an image. If needed,
the user or CI can make the maintained image available first:

```console
docker pull python:3.12-slim
```

Choose a run directory outside the current source root, then run the same plan and application:

```console
donewitness verify \
  --plan examples/greeting.plan.json \
  --base-url http://127.0.0.1:8765 \
  --run-dir ../donewitness-runs/greeting-docker \
  --isolation docker \
  --isolation-image python:3.12-slim \
  --app-command python examples/greeting_app.py --host 0.0.0.0 --port 8765
```

`--app-command` remains explicit argv and must remain the final DoneWitness option. Docker mode
requires an exact `127.0.0.1` base-url host and explicit TCP port. The application inside the
container must listen on `0.0.0.0` at that same port; DoneWitness publishes only that port to the
host's `127.0.0.1`.

The fixed `donewitness-docker-baseline-v1` profile:

- mounts the explicit selected execution root at `/workspace` read-only, disables recursive
  propagation of nested host submounts, and uses `/workspace` as the container working directory;
- rejects a filesystem/drive-root source, an unsafe comma-delimited mount path, an in-source run
  directory, and images declaring Docker `VOLUME` paths;
- uses a read-only image/root filesystem and read-only source bind, with explicit ephemeral writable
  storage at a private 64 MiB `/tmp` tmpfs and Docker's 64 MiB `/dev/shm`; sets `HOME=/tmp`, creates
  no writable host bind, and accepts no Docker volume;
- runs as numeric user `65534:65534`, drops all Linux capabilities, enables
  `no-new-privileges`, disables the image healthcheck, and explicitly replaces the image entrypoint
  with the reviewed application executable;
- forwards no arbitrary host environment variables or secrets and mounts neither host home paths
  nor the Docker socket;
- applies 512 MiB memory, 1.0 CPU, 256 PID, 64 MiB `/dev/shm`, and 64 MiB `/tmp` limits; and
- creates one uniquely named internal bridge network and one container; if Docker retains but does
  not activate the requested mapping for an internal-only bridge, a bounded stdlib TCP relay binds
  only the exact host-loopback port and forwards only to that container IP/port; and
- stops the relay/container, inspects, force-removes when necessary, and confirms removal of the
  exact managed resources.

This is an optional Docker isolation baseline that reduces host exposure. It is not a VM or proof
that arbitrary malicious code cannot affect trusted infrastructure. Docker Engine or Docker
Desktop, the Linux VM/kernel/runtime, and the host remain trusted. An internal Docker bridge is
intended to remove normal external connectivity, but runtime-specific Docker host/gateway services
may remain reachable. M8 provides no per-destination egress rules, host-firewall management, proxy
allowlists, DNS filtering, cloud-metadata firewall, image signatures, registry authenticity,
attestation, or remote execution. The internal network constrains the application container, not the
host-side Playwright Chromium process; untrusted page content may still initiate browser-side
third-party network requests. Docker/runtime also owns standard virtual and special filesystem
mounts, so this profile does not claim complete filesystem immutability or VM-grade isolation.

Invalid or unsupported Docker requests fail with exit `2` before application startup and never
downgrade to direct execution. Failures after a valid preflight, including early container exit,
readiness timeout, Docker runtime loss, or unconfirmed cleanup, produce reviewable incomplete
output and exit `3` unless a real browser assertion `FAIL` was already established.

If startup fails or you interrupt it after Docker preflight, DoneWitness attempts to
remove only the container and network named for that run, even if Docker never returned
a creation result. It inspects both names to confirm removal. If you interrupt startup,
a finalized receipt records `UNKNOWN` and lists any cleanup uncertainty under limitations.
For other startup errors reported in a receipt, check each criterion's reason for the
cleanup warning.

## Inspection and exit codes

Inspect a finalized bundle without rerunning the application or Chromium:

```console
donewitness inspect --run-dir .donewitness/demo-run
```

For an intact receipt v2–v5 bundle, `inspect` exits `0` and prints the recorded verdict
and `Integrity: OK`, even for `FAIL` or `UNKNOWN`. For v5,
inspection also requires `receipt.txt` to be a regular file in the run directory with exactly the
UTF-8 bytes rendered from `receipt.json`. Historical v2–v4 bundles use the JSON receipt, manifest,
and artifacts for inspection.

Invalid inspection input, including a missing or unsupported JSON receipt, exits `2`.
Manifest-binding mismatches, missing or corrupt evidence, and
missing, unreadable, unsafe, or mismatched v5 text receipts emit an integrity warning and exit `3`.
Inspection is read-only and preserves the recorded verdict. `verify` runs the same inspection
before reporting a trusted verdict or emitting its machine summary.

`validate --plan PATH` checks Plan v1, v2, or v3 offline. It prints the schema version,
criterion count, and canonical digest and exits `0` for a valid plan. Invalid input exits `2`.

`verify` exits `0` for `PASS`, `1` for `FAIL`, `2` for invalid invocation or input, and `3`
for `UNKNOWN` or failure to produce a trustworthy result. In a finalized bundle, any
criterion with `FAIL` takes precedence over `UNKNOWN` and incomplete execution.
The readiness timeout defaults to 10,000 ms. Use `--startup-timeout-ms` to set it
from 100 to 60,000 ms.

## Verification Plan versions

Plan v1 remains the published criteria-only format from M2. Its schema and canonical password-reset
digest are unchanged:

```json
{
  "schema_version": 1,
  "task": "Implement password reset",
  "criteria": [
    {
      "id": "AC-001",
      "description": "A user can request a password reset"
    },
    {
      "id": "AC-002",
      "description": "Invalid reset tokens are rejected"
    }
  ]
}
```

See [`examples/password-reset.plan.json`](../examples/password-reset.plan.json) for a valid plan. The displayed SHA-256 digest fingerprints the validated plan's canonical content; it helps detect changes but is not a security or authenticity guarantee.
Plan v1 remains loadable and digest-compatible, but executable local verification requires Plan v2 or v3
because v1 contains no frozen procedure.

Plan v2 adds one strict browser procedure per criterion:

```json
{
  "schema_version": 2,
  "task": "Verify greeting flow",
  "criteria": [
    {
      "id": "AC-001",
      "description": "A greeting becomes visible after entering a name",
      "procedure": {
        "type": "browser",
        "timeout_ms": 5000,
        "steps": [
          {"type": "navigate", "path": "/"},
          {"type": "fill", "selector": "#name", "value": "Ada"},
          {"type": "click", "selector": "#greet"},
          {"type": "assert_visible", "selector": "#message"}
        ]
      }
    }
  ]
}
```

See [`examples/greeting.plan.json`](../examples/greeting.plan.json). Plan v2 requires
`assert_visible`. [Plan v3](PLANS.md) requires at least one of `assert_visible`,
`assert_text`, `assert_value`, `assert_count`, or `assert_hidden` per procedure.
Both versions require an initial `navigate` with a local path and use a
per-step timeout of 100 to 30,000 ms (default 5,000). Unsupported step types and
blank selectors are invalid input.

Validation does not parse selector syntax. For example, `[` in `assert_visible` can
produce `FAIL` in v2. After a failed assertion, v3 checks the locator and reports
an invalid selector as `UNKNOWN`. Selector errors during `fill` or `click` yield
`UNKNOWN` in both versions.

The CLI and library accept only loopback `http` or `https` base URLs, launch Playwright-managed
Chromium headlessly with a fixed 1280×720 viewport, and create a fresh `BrowserContext` for every
criterion. Fresh contexts isolate browser state. A loaded page may make third-party requests.
Direct mode uses the caller's environment and permissions and runs in the invocation directory
unless `--revision` selects a disposable worktree.

TCP readiness only establishes that the configured endpoint accepts connections.
Before starting the managed command, the CLI requires the configured endpoint to be closed. It then
waits for the endpoint to begin accepting connections after startup. An already-listening endpoint
is rejected with exit code `2` so an obvious stale or unrelated service cannot be attributed to the
managed command. This closed-to-accepting check is an attribution guard, not cryptographic process
identity or proof of port ownership.

## Evidence capture

When browser verification runs, the default policy attempts to store one small JSON
browser observation per criterion. Each `PASS` or `FAIL` must reference an intact observation
for that criterion. Screenshots, traces, console errors, and network summaries require
explicit library opt-in and cannot replace the observation. Default limits are 128 artifacts
per run, eight per criterion, 16 MiB per artifact, and 256 KiB per textual artifact.
Console and network collection are capped at 100 and 200 entries respectively.

Network summaries contain method, scheme, host, path, status, resource type, and success state. They
exclude bodies, cookies, headers, URL query strings, and fragments. Console/runtime error and
caller-supplied process-log text passes through small best-effort redaction for common authorization,
password, token, API-key, and secret forms. This is not a guarantee that arbitrary application
content contains no secrets. Explicit screenshots and traces may contain sensitive visible page
data or browser state.

Artifacts and `evidence-manifest.json` are retained under the caller-supplied run root; retention and
deletion are currently the caller's responsibility. Manifest SHA-256 values detect byte changes but
are integrity indicators, not signatures, authentication, or cryptographic attestation.

Receipts v2–v5 record the SHA-256 of the exact persisted manifest bytes. This detects accidental
modification, stale or partially copied files, and unsynchronized artifact replacement when the
receipt is trusted. It does not establish authenticity: an attacker able to modify the receipt,
manifest, and artifacts can recompute all unkeyed hashes consistently.

Without `--revision`, Git provenance is captured read-only from the invocation directory using
bounded Git commands. DoneWitness remains usable when Git is absent or the directory is outside a
repository. When `dirty_worktree` is true, the recorded HEAD revision does not uniquely identify
the current-worktree source bytes. With `--revision`, provenance instead identifies the exact clean
disposable source commit while receipts v4 and v5 separately record caller HEAD/dirty state, the explicit
post-run source state (`clean`, `dirty`, or `unknown`), and cleanup confirmation. An unavailable
status inspection is recorded as `unknown`; it is not falsely reported as an application mutation.

Receipt v3 preserves receipt-v2 environment, provenance, manifest binding, criteria, and verdict
semantics while adding structured execution metadata. Direct runs record `isolation_mode: "none"`.
Docker runs additionally record the fixed profile name, Docker server version, supplied mutable
image reference, and resolved local image ID. The ID identifies the exact local image used; it is
not a registry signature, provenance attestation, or authenticity claim. Historical receipt v1 and
v2 files remain loadable. Receipt v4 preserves all v3 fields and adds discriminated source
selection plus repository-relative-or-external plan-source metadata. Receipt v5 keeps those fields
and requires byte-for-byte agreement between the text receipt and the JSON receipt's text rendering.
External plans never expose an absolute plan path in the receipt.

The plan object loaded before execution remains the authoritative frozen snapshot. After run
finalization DoneWitness canonically reloads the original plan path; a semantic change, deletion, or
invalid replacement produces a warning while preserving the receipt digest and verdict for the
frozen snapshot. Formatting-only equivalent rewrites do not warn.

Equivalent maintained runs are expected to agree on deterministic verification semantics such as
plan digest, criterion order/verdict/reason, tool/source metadata, and browser-observation content.
Complete directories need not be byte-identical: UTC capture times, runtime-selected ports in
process logs, their artifact digests, and the resulting manifest digest are intentionally dynamic.

## Run directory

If the executable cannot start in direct mode, a finalized `UNKNOWN` run contains only the
three top-level files below. The manifest lists no artifacts and the criteria have no evidence references.
Runs with captured evidence also include an `artifacts/` directory.

```text
<run-dir>/
  evidence-manifest.json
  receipt.json
  receipt.txt
  artifacts/
    ...
```

DoneWitness drains application stdout and stderr together. When there is output, it attempts
to save one bounded, best-effort-redacted log and marks any truncation. Screenshots and traces
remain opt-in library captures and may contain sensitive application data. Run retention and
deletion remain the user's responsibility.

## Troubleshooting

- **Chromium is missing:** run `python -m playwright install chromium`.
- **Port already in use or already accepting connections:** choose another free port and pass the
  same value in `--base-url` and after the final `--app-command ... --port` argument. DoneWitness
  refuses to start the command when it cannot safely attribute an already-listening endpoint.
- **Application never becomes ready:** check the configured host/port and any available
  process log. Increase `--startup-timeout-ms` only when startup legitimately needs more time.
- **Run directory already contains files:** choose a new directory or explicitly empty the intended
  directory before starting. DoneWitness will not overwrite it.
- **Docker is unavailable or too old:** Docker mode requires a reachable Docker Engine 28+ server
  using Linux containers. Direct mode remains available without Docker.
- **Docker image is missing:** pull or build the selected image explicitly before verification;
  DoneWitness does not pull it.
- **Docker run directory is rejected:** choose a new or empty path outside the selected source root.
- **Docker application never becomes ready:** ensure it binds `0.0.0.0` at the exact port used in
  the `127.0.0.1` base URL.
- **Revision is rejected:** ensure the selector identifies one commit already available locally and
  that the selected tree contains no submodule/gitlink entries.
- **Revision cleanup is unconfirmed:** check the receipt limitations even on exit `1`.
  Use `git worktree list` to review any remaining registration. DoneWitness does not run a
  repository-wide prune.

The first release is deliberately limited to **locally runnable web applications** and a CLI-first experience. It will not be a hosted platform, coding-agent orchestrator, team dashboard, or general-purpose mobile and desktop testing system.

## Project documents

- [Product definition](PRODUCT.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Generic CI contract](CI.md)
- [Security and privacy boundaries](SECURITY_AND_PRIVACY.md)
- [Failure modes](FAILURE_MODES.md)
- [Compatibility](COMPATIBILITY.md)
- [Packaging](PACKAGING.md)
- [Versioning policy](VERSIONING.md)
- [Release runbook](RELEASE.md)
- [v0.1.0 release notes](releases/v0.1.0.md)
- [Contributing](../CONTRIBUTING.md)
- [Security policy](../SECURITY.md)
- [Contributor and coding-agent rules](../AGENTS.md)

The documented CLI exit codes and versioned plan, receipt, evidence-manifest, and machine-output
formats are the supported compatibility surfaces. Undocumented Python internals are not a stable
API before 1.0.
