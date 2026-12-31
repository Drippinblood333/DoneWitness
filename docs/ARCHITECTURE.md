# v0.1 Architecture

The v0.2 extension keeps these boundaries and receipt/evidence schemas. Explicit
Plan v3 models in `browser_plan_v3.py` add four business-state assertions to the
same executor. Legacy models remain unchanged. CLI dependencies load only for the
selected command, so help/version need only stdlib and package metadata, and offline
validation/inspection do not import Playwright. No verifier registry or plugin
abstraction is introduced. See [PLANS.md](PLANS.md).

## Architectural goal

The smallest useful DoneWitness system is a local CLI that loads a frozen verification plan, coordinates deterministic verifiers, stores bounded evidence on disk, and emits a proof receipt. The architecture should make incorrect success difficult: domain verdict rules remain explicit, verifier failures remain visible, and no builder-specific SDK participates in the core.

M0 defined these boundaries and contracts. M9 composes versioned Plan v2 execution, bounded direct
and opt-in Docker application lifecycles, deterministic browser verification, durable evidence
authority, real verification results, receipt v4 source-selection metadata, read-only current-source
provenance, optional disposable Git worktrees, and post-run integrity inspection into the minimum
complete CLI flow. The v0.1 release layer adds a presentation-only machine summary, host
qualification, and built-artifact release tests without changing verification authority or runtime
architecture. M11 release preparation changes packaging and publication metadata only.

## System context and trust boundary

`donewitness verify` requires a plan, a loopback base URL, a new or empty run directory, and an
application startup command. Review the plan and command before execution. The application and its
builder-produced tests are **untrusted inputs**. DoneWitness's own verifier code, frozen plan,
run metadata, and evidence hashes form the verification side of the boundary.

Direct application commands run with the current user's permissions. M8 adds one optional Docker
isolation baseline that reduces host exposure but trusts Docker Engine or Docker Desktop, its Linux
VM/kernel/runtime, and the host. It is not a VM or a proof about arbitrary malicious code. Evidence
may also contain sensitive application data, so collection must be allowlisted, bounded, and
redactable.

## Core concepts

These are the product's conceptual schemas. Plan v1 retains the criteria-only M2 contract. Plan v2
adds immutable `BrowserAcceptanceCriterion` and `BrowserProcedure` models. M3's evidence-requiring
`VerificationResult` and receipt-v1 contract remain unchanged. M5 adds immutable
`EvidenceArtifact` and `EvidenceManifest` models without adding evidence policy to either plan
version. M7 adds receipt v2 around the same verdict semantics. M8 adds receipt v3 with explicit
direct or Docker execution metadata. M9 adds receipt v4 with discriminated current/disposable source
selection and repository-relative-or-external caller-plan provenance while preserving those semantics.

### Task

The plan's `task` is a nonblank string describing the requested work.

### AcceptanceCriterion

Each criterion has a unique `id` and a `description`. Plans v2 and v3 also require an inline
browser `procedure`. Criteria are ordered, reviewed, and snapshotted before a run.

### VerificationRun

One attempt to verify a frozen plan. The run records the plan digest, environment, completion
state, results, and evidence references. Git provenance includes the revision and a dirty-state
flag when available. Capture timestamps belong to individual evidence artifacts.

### VerificationResult

Each result contains a criterion identifier, verdict, reason, and evidence references.
`PASS` and `FAIL` require evidence. `UNKNOWN` can have no references, for example when the
application cannot start. Unsupported procedures are rejected during plan validation.

### Evidence

Metadata for an observation produced during verification: a stable identifier, fixed kind, portable
relative artifact path, media type, UTC capture time, producing verifier, byte size, SHA-256 digest,
criterion association when applicable, and redaction status. M5 supports browser observations,
screenshots, Playwright traces, console errors, bounded network summaries, and caller-supplied
process logs. Evidence is an observation, not a verdict by itself, and its digest is an integrity
indicator rather than cryptographic attestation.

### ProofReceipt

A finalized run can have a receipt even when execution was incomplete. Receipt v1 records
the frozen criteria, runtime environment, completion state, and verdict. Receipt v2 adds
the Playwright package version, structured source provenance, and the SHA-256 digest of the
exact persisted manifest bytes. Receipt v3 preserves those fields and adds structured execution
metadata: every new run records `isolation_mode`, while Docker runs also record the fixed isolation
profile, Docker server version, supplied image reference, and resolved local image ID. All versions
retain the same criteria, completion, and aggregate verdict semantics. The image ID identifies the
actual local image used without claiming registry authenticity, signature verification, or
attestation. Receipt v4 preserves every v3 field and additionally records whether the caller source
or a disposable worktree was used. Disposable selection records the requested selector, one frozen
exact commit, caller HEAD and dirty state, tri-state post-run source state (`clean`, `dirty`, or
`unknown`), and exact cleanup confirmation. Inspection failure is `unknown`, independent from
cleanup confirmation, and never asserts that the application modified the source.
Plan-source metadata records a POSIX repository-relative caller path with caller revision/dirty state
or only `kind: external`; it never serializes an external absolute path.
Receipt v5 keeps the v4 JSON fields and requires the persisted text receipt to match its deterministic
UTF-8 rendering.

The deterministic aggregate rule is:

- `FAIL` if any criterion is `FAIL`;
- otherwise `UNKNOWN` if any criterion is `UNKNOWN` or the run did not complete reliably;
- otherwise `PASS` only when every criterion is `PASS` and the criteria set is non-empty.

### Verifier

A future narrow internal protocol for multiple deterministic verification mechanisms. M4 does not
introduce this abstraction because only one concrete verifier exists. A verifier must not mutate
criteria, aggregate a run, render receipts, or decide whether an implementation should be merged.

### BrowserVerifier

The browser library executor backed by Playwright. It accepts a loopback HTTP(S) origin separately from a
frozen Plan v2 or v3, launches one headless Chromium browser with a fixed viewport, and gives each
criterion a fresh `BrowserContext` and page. Both versions support `navigate`, `fill`, `click`, and
`assert_visible`. Plan v3 adds `assert_text`, `assert_value`, `assert_count`, and `assert_hidden`.
The executor uses bounded timeouts and Playwright auto-waiting. The original M4 path still
returns only internal `BrowserExecutionResult` objects and requires no filesystem. M5's explicit
evidence-enabled path reuses that same step engine, records only a minimal observation by default,
and requires opt-in for screenshots, traces, console errors, and network summaries.

Fresh contexts isolate cookies, local storage, session storage, and page state between criteria.
They do not isolate the browser or application from the host. The externally started application
runs with normal user permissions in direct mode; the optional Docker route applies the separate
baseline below. Browser pages themselves may make third-party network requests.

### EvidenceStore and result bridge

`EvidenceStore` owns bounded, non-overwriting local artifact writes beneath a caller-supplied run
root. Finalized bytes are measured from disk, recorded with portable relative paths, and checked for
regular-file containment, size, and SHA-256 digest. The manifest can move with its complete run
directory. Default limits are 128 artifacts per run, eight per criterion, 16 MiB per artifact,
256 KiB per text artifact, 100 console entries, and 200 network entries.

Rich capture is privacy-sensitive. Network summaries omit headers, bodies, cookies, queries, and
fragments. Console/runtime errors and process-log text receive best-effort common-secret redaction;
screenshots and traces may still contain page data. Evidence retention is controlled by the caller.

The result bridge requires exact criterion coverage for v2 and v3. A browser `PASS` or `FAIL` becomes a
conclusive `VerificationResult` only when every referenced artifact is present in the supplied
manifest and passes integrity verification, and those references include an intact
`browser_observation`. Screenshots, traces, console errors, network summaries, and process logs are
supplemental and cannot substitute for that baseline observation. Missing, unsafe, or corrupt
evidence downgrades the outcome to `UNKNOWN`; evidence never upgrades an existing `UNKNOWN`. The
bridge stops at results and does not render a receipt or manage an application process.

### ManagedApplication

`ManagedApplication` runs an explicit argv with `shell=False` in the selected execution directory
with the caller's environment. It merges and continuously drains stdout/stderr while retaining a
bounded prefix. TCP readiness against the validated loopback origin is deadline-bound and checks
for early process exit. Shutdown requests termination, waits briefly, escalates to force-kill, and
waits for owned processes to disappear. POSIX launches use a separate session and own that process
group even if its direct group leader exits before cleanup; the group receives bounded SIGTERM then
SIGKILL escalation when necessary. Windows continues to guarantee the directly managed process
only. This adapter never decides a verdict.

### Docker isolation adapter

`isolation.py` uses only stdlib subprocess calls, explicit argv, `shell=False`, and bounded
timeouts. Docker validation runs only when `--isolation docker` is selected. Preflight requires a
reachable Docker Engine server 28+ using Linux containers, an exact `127.0.0.1` base URL with an
explicit port, a local Unix-socket or named-pipe Docker endpoint, a safely representable non-root selected source directory, an out-of-source run
directory, and an already-local image with a valid `sha256:` ID and no declared `VOLUME` paths. It
never silently falls back to direct execution, pulls an image, or accepts raw Docker arguments.

`DockerManagedApplication` creates one collision-resistant, labeled, internal bridge network and
starts one named container through an attached foreground Docker CLI process so combined output is
continuously drained with bounded retention. The image ID is pinned with `--pull never`; the
explicit application executable replaces image `ENTRYPOINT`. The source cwd is the only host bind
mount and is read-only at `/workspace`; `bind-recursive=disabled` prevents nested source submounts
from propagating into the container. The run directory, host home, credentials, devices, and Docker
socket are not mounted, and there are no writable host binds or Docker volumes. The image/root
filesystem is read-only. Explicit ephemeral writable storage includes a private 64 MiB `/tmp` tmpfs
with `HOME=/tmp` and Docker's 64 MiB `/dev/shm`; Docker/runtime also owns its standard virtual and
special filesystem mounts. These controls do not imply complete immutability or VM-grade isolation.

The fixed profile runs as `65534:65534`, drops all capabilities, sets `no-new-privileges`, disables
the image healthcheck, and limits memory to 512 MiB, CPU to 1.0, PIDs to 256, `/dev/shm` to 64 MiB,
and `/tmp` to 64 MiB. Only the verification TCP port is published to host `127.0.0.1`, with the
same container port; the application must therefore bind `0.0.0.0` internally. The container
receives only minimal DoneWitness-controlled environment values in addition to the selected
image's own declared environment, never arbitrary host variables.

Some Docker Engine configurations retain `HostConfig.PortBindings` but do not activate a host
mapping for a container attached only to an internal bridge. After proving the exact container
target accepts TCP, DoneWitness detects this state and creates a bounded stdlib TCP relay bound only
to `127.0.0.1:<verification-port>` and forwarding only to the exact managed container IP and same
port. This fallback adds no network, container, host bind mount, Docker-socket access, or external
listener. It is owned and cleaned by the Docker application lifecycle.

On shutdown, DoneWitness stops any loopback relay and finalizes the attached Docker client
before inspecting the named container. Unless the container is already absent, it requests a
bounded stop, escalates to a kill if needed, and requests forced removal. It checks that the
container is gone, removes and checks the named network, then joins the output reader.
Unconfirmed cleanup makes the run incomplete. A finalized `FAIL` still takes precedence.

The internal bridge is intended to remove normal external connectivity, but Docker-managed host or
gateway services may remain reachable depending on host/runtime configuration. M8 adds no
per-destination egress policy, firewall management, proxy allowlist, DNS filtering, metadata
firewall, sidecar, image signature, attestation, remote Docker host, or remote execution. The
internal network constrains the application container; host-side Playwright Chromium remains outside
that network, so untrusted page content may still initiate browser-side third-party requests.

### Local verification orchestration

The CLI captures the invocation root once and resolves the caller plan and run-directory paths
against it. The caller plan is loaded and frozen before any disposable worktree exists; later drift
checks reread that original caller path. The local verification use case validates the loopback origin and probes its TCP endpoint before creating
permanent run output or starting the command. An endpoint that is already accepting connections is
invalid run configuration; requiring a closed-to-accepting transition prevents obvious stale-service
attribution but does not prove PID-level port ownership. The use case then preflights a new or empty
run directory. After readiness it uses the existing evidence-enabled `BrowserVerifier`, stops the
application, saves any available process output within the configured limit, verifies and writes
the evidence manifest, reloads and verifies that manifest, and only then calls the result bridge.
Startup and readiness failures produce ordered `UNKNOWN` results without browser observations.
An unexpected application exit detected after browser execution makes the run incomplete. If an interrupt stops
the browser before it returns the full set of results, all criteria receive `UNKNOWN`.

Application cleanup precedes disposable-source inspection. When revision mode is active,
orchestration checks Git status and attempts to remove the exact worktree and verify that
its registration and path are gone before finalizing the bundle. If the source is dirty,
its state is unknown, or removal is unconfirmed, the run is incomplete even when the verdict is `FAIL`.

Receipt construction remains pure and uses the shared task and criterion snapshots of supported
plans. The CLI emitted receipt v2 through M7, v3 in M8, and v4 beginning in M9. Current runs emit
receipt v5 after hashing the exact persisted manifest bytes. The CLI atomically creates `receipt.json`
and `receipt.txt` and performs the same read-only integrity inspection exposed by `inspect` before
reporting a trusted result. A final canonical reload of the original plan source warns about
post-snapshot semantic drift while preserving the frozen receipt and verdict.

### Source provenance and run inspection

The Git adapters use bounded stdlib subprocess calls with explicit argv, `shell=False`, disabled
stdin prompts, and no network operation. Current mode reads HEAD and porcelain status but never
stores an absolute repository path, diff, or status body. Git absence and non-repository directories
remain explicit unavailable metadata and do not alter the verdict.

When `--revision` is present, `worktree.py` verifies the invocation is in a local repository,
resolves the option-safe selector once to a lowercase 40-hex commit, captures caller HEAD/dirty
state, and rejects any recursive tree entry with mode `160000`. It creates one detached worktree
under a system-temporary parent using an empty hooks directory, verifies exact HEAD and clean status,
and passes only the frozen SHA to `git worktree add`. Direct execution receives the selected root as
an explicit subprocess `cwd`; Docker receives the same explicit source root. Cleanup addresses only
that registration and never runs global `worktree prune`. The adapter never fetches, pulls, clones,
checks out, resets, stages, or cleans the caller worktree.

Creating the disposable worktree temporarily updates Git's administrative worktree registration,
but the caller HEAD, index, staged/unstaged changes, untracked files, and working files are not part
of the selected execution root and are not modified. The local Git executable and local Git
configuration are trusted. Redirecting hooks to an empty directory does not sandbox arbitrary
checkout filters or other locally configured Git behavior, and DoneWitness does not hydrate or
otherwise manage Git LFS objects.

Run inspection is read-only. It loads receipt v2–v5, compares its manifest digest to the exact
manifest bytes, checks artifact paths, sizes, and SHA-256 digests, and validates receipt evidence
references and criterion associations. For v5 it also checks that `receipt.txt` is a regular file
whose exact bytes match the v5 UTF-8 rendering. The recorded verdict remains authoritative after
inspection succeeds. Someone who controls the entire bundle can recompute the unkeyed digests.

### CLI

The CLI is the composition root. `verify` accepts Plan v2 or v3, a loopback base URL, a
new or empty run directory, a bounded startup timeout, optional `--revision`, optional
`--isolation {none,docker}` and local image reference, and a final application argv. Direct mode and
current-worktree source selection are the defaults. It maps the finalized
receipt to `0`/`1`/`3` for `PASS`/`FAIL`/`UNKNOWN`. Invalid invocation or input exits `2`.
Operational or integrity failures that prevent a trusted result exit `3`.
Business rules, browser code, lifecycle state, and receipt aggregation do not live in handlers.
`inspect --run-dir` returns `0` for an intact v2–v5 bundle, `2` for invalid input or an unsupported
receipt, and `3` for an integrity warning.

The [ecosystem adapters](ECOSYSTEM.md) use the same verdict and inspection rules. The
optional MCP server calls the local verification functions and returns an `exit_code` in
each tool result. The composite GitHub Action runs the CLI, checks the bundle against the
JSON summary, and requires a verified `PASS` at its final gate.

v0.1 keeps text and JSON as outer presentation modes. The versioned JSON summary is emitted only
after the receipt/manifest bundle is finalized and the existing read-only self-inspection succeeds;
it references those authoritative files and does not independently decide the verdict. Its schema
version is independent from the receipt schema. CI-vendor integration remains outside core source,
and distribution smoke scripts remain release-test tooling rather than a product execution adapter.
Linux/Windows support qualification is a release-testing claim, not a new domain model.

## Proposed module boundaries

Once implementation begins, start with a single Python package and only the modules needed by the active milestone:

```text
donewitness/
  application.py     # bounded subprocess lifecycle, output drain, and TCP readiness
  domain.py          # core models and verdict rules
  browser_plan.py    # pure Plan v2 browser procedure models
  browser.py         # concrete Playwright execution and internal outcomes
  plan.py            # version dispatch, loading, validation, and snapshot digest
  run.py             # evidence-authoritative local verification orchestration
  evidence.py        # artifact capture and manifest operations
  provenance.py      # bounded read-only Git source metadata
  worktree.py        # local revision resolution and exact disposable worktree ownership
  isolation.py       # optional Docker preflight, fixed profile, lifecycle, and cleanup
  inspection.py      # read-only receipt/manifest/artifact integrity checks
  receipt.py         # versioned receipt construction, rendering, and loading
  cli.py             # arguments, composition, user-facing exits
```

This is a boundary sketch, not a requirement to create every file at once. Split a module only when the milestone gives it real behavior and tests. Filesystem, subprocess, browser, Git, and Docker operations are outer adapters. The core never imports the CLI or a vendor SDK.

## Dependency direction

Dependencies point inward:

```text
CLI / browser / filesystem / subprocess / future Git adapters
                         ↓
             application orchestration
                         ↓
         domain models and verdict policies
```

- Domain models know nothing about Playwright, Typer/argparse, Git, Docker, CI, or LLM providers.
- Orchestration depends on small verifier and evidence interfaces, not concrete browser internals.
- Adapters translate external behavior into domain results and evidence metadata.
- Receipt rendering consumes completed domain records; it does not recalculate verification through hidden heuristics.

Use direct function calls and local files in v0.1. There is no need for services, a database, an event bus, dependency-injection framework, or distributed protocol.

## Deterministic versus LLM-assisted behavior

The v0.1 deterministic path includes schema validation, plan hashing, application readiness checks, declared browser procedures, explicit assertions, evidence capture, result aggregation, receipt rendering, and exit codes. Given equivalent application state and environment, these operations should be replayable and explain discrepancies.

Equivalent maintained runs compare stable semantics rather than claiming byte-identical run roots.
Evidence capture timestamps, selected ports in process logs, their derived artifact hashes, and the
resulting manifest digest may differ while criterion outcomes and browser-observation content remain
stable.

LLMs may later help propose acceptance criteria, translate natural language into a draft plan, or explore an interface for candidate failures. Their output must remain reviewable input: it cannot rewrite frozen criteria, suppress evidence, or directly turn uncertainty into a passing verdict. Provider adapters, if added, stay outside the core and use a provider-neutral request/response boundary. DoneWitness must remain fully useful without any LLM API.

## Vendor neutrality

DoneWitness operates on repository state, commands, URLs, plans, observations, and artifacts—not on a coding agent's private API or conversation format. Builder provenance may be optional receipt metadata, but it cannot affect verdict semantics. Integrations for Codex, Claude Code, Cursor, or future agents should only translate their outputs into the same generic task/worktree inputs. No vendor name appears in core identifiers, schemas, or required configuration.

## Failure semantics

Plans v2 and v3 reject unsupported procedure or step syntax. For a valid browser procedure,
`PASS` means every step and declared assertion succeeded. `FAIL` indicates an assertion failure,
which can include invalid selectors in v2 (see [failure modes](FAILURE_MODES.md)).
`UNKNOWN` means execution could not establish the criterion, for example because of
browser infrastructure failure, unreachable navigation, or a fill/click failure
before an assertion. Unexpected DoneWitness programming bugs still surface rather than being
silently converted to `UNKNOWN`. Evidence capture failure is not an application `FAIL`; insufficient
or invalid durable evidence prevents a conclusive outcome from crossing into the domain result.
Startup failure, early exit, readiness timeout, interruption, and unreliable cleanup are operational
uncertainty. They cannot create an application `FAIL`; an already established real `FAIL` remains
authoritative under receipt aggregation even when the run later becomes incomplete.

## Largest technical risks

1. **False confidence:** weak assertions or an incorrect aggregate rule can produce a credible but unjustified `PASS`.
2. **Acceptance integrity:** a builder can influence criteria or tests unless their provenance and pre-run snapshot are visible and protected.
3. **Nondeterministic web behavior:** timing, state leakage, animations, and third-party dependencies can cause flaky results.
4. **Unsafe local execution:** direct execution has normal user authority; Docker mode reduces
   exposure but still trusts the host, Docker runtime, and Linux kernel boundary.
5. **Evidence quality and privacy:** too little evidence is not auditable; too much can leak secrets, become expensive, or obscure the relevant fact.

These risks should be addressed through explicit semantics, focused fixtures, artifact limits, redaction, reproducibility metadata, and later isolation—not through premature distributed infrastructure.

## Over-engineering traps

Avoid a universal agent abstraction before a real integration exists, plugin marketplaces, microservices, persistent metadata databases, event sourcing, remote workers, generalized workflow DSLs, self-healing LLM loops, and exhaustive artifact pipelines. A small typed plan, one orchestration path, one deterministic browser verifier, local artifact storage, and two receipt renderings are enough to test the v0.1 thesis.
