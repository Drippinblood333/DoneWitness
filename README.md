# DoneWitness

[![CI](https://github.com/Drippinblood333/DoneWitness/actions/workflows/ci.yml/badge.svg)](https://github.com/Drippinblood333/DoneWitness/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/donewitness?color=2563eb)](https://pypi.org/project/donewitness/)
[![Python](https://img.shields.io/badge/python-3.12%E2%80%933.14-64748b)](https://github.com/Drippinblood333/DoneWitness/blob/main/pyproject.toml)
[![License](https://img.shields.io/badge/license-Apache--2.0-64748b)](https://github.com/Drippinblood333/DoneWitness/blob/main/LICENSE)

[Quickstart](#try-it) · [Release notes](https://github.com/Drippinblood333/DoneWitness/releases/tag/v0.2.0) · [中文](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/README.zh-CN.md)

The DoneWitness CLI checks an AI-built web app locally in Chromium and writes a
**PASS**, **FAIL**, or **UNKNOWN** receipt with evidence for each conclusive check.

![DoneWitness checks an expense app that says “Saved”. Validation and totals pass, but the expense disappears after navigation and persistence fails.](docs/assets/demo.gif)

## Try it

Use Bash and a Python 3.12–3.14 virtual environment in the [v0.2.0 checkout](#get-the-examples).

```bash
python -m pip install donewitness==0.2.0 && python -m playwright install --only-shell chromium
donewitness verify --plan examples/expenses.plan.json \
  --base-url http://127.0.0.1:8765 --run-dir .donewitness/fake-save \
  --app-command python examples/expenses_app.py --fault fake-save
```

**Expect `FAIL` (exit 1).** The app says “Saved”, but the expense disappears on reload.
Open `.donewitness/fake-save/receipt.txt` to see which check failed.
No LLM, account, or hosted service is required.

### Get the examples

If you don't have the repository yet, clone the examples that match the package,
then run the commands above from the repository root.

```console
git clone --depth 1 --branch v0.2.0 https://github.com/Drippinblood333/DoneWitness.git
cd DoneWitness
```

### Read the receipt

```bash
grep -E "AC-|assert_count" .donewitness/fake-save/receipt.txt
donewitness inspect --run-dir .donewitness/fake-save
```

`AC-PERSISTENCE` fails at step 7 when Chromium counts the expenses after navigation.
`Integrity: OK` means the evidence checks out even though the app failed.

Check the installed version, validate the plan offline, then run the working app
with the same plan. All three criteria should pass.

```bash
donewitness --version
donewitness validate --plan examples/expenses.plan.json
donewitness verify --plan examples/expenses.plan.json \
  --base-url http://127.0.0.1:8765 --run-dir .donewitness/expenses \
  --app-command python examples/expenses_app.py
donewitness inspect --run-dir .donewitness/expenses
```

Add `--fault wrong-total` to try the calculation defect. Choose a new or empty run directory
each time. `--app-command` must be the final DoneWitness option because everything
after it belongs to your application command. `python -m donewitness` is equivalent
to the console command. On Linux, Chromium may need system dependencies. See the
[setup guide](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/CLI_REFERENCE.md).

## The page says “Saved”. Did it save?

The expense demo runs **one acceptance plan against three implementations**.

| Implementation | Input validation | Total & form state | Saved after navigation |
| --- | --- | --- | --- |
| Working app | PASS | PASS | PASS |
| Wrong total | PASS | **FAIL** | PASS |
| Fake save | PASS | PASS | **FAIL** |

These are real Chromium runs against controlled faults. The example uses localStorage.
It doesn't test backend durability or show that DoneWitness can catch every bug.

The [todo app verification record](docs/REAL_USE_EVIDENCE.md) includes a plan frozen
before implementation, excerpts from both receipts and a separate server restart check.

**v0.2.0** adds text, value, count, and hidden-state assertions, offline plan validation,
and lighter CLI startup. Measured help/version startup dropped **69–72%** on one Windows
machine. No new runtime dependencies. [Measurements and limits](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/releases/v0.2.0-evidence.md).

## Use it on your application

1. Write or review the acceptance criteria **before** verification.
2. Adapt the [example plan](https://github.com/Drippinblood333/DoneWitness/blob/main/examples/expenses.plan.json) to your application.
3. Run `validate --plan ...` to catch format errors without launching anything.
4. Run `verify` with your local URL and startup command.
5. Review the receipt and decide whether the covered behavior is acceptable.

`validate` exits 0 for a valid plan and 2 for invalid input. `inspect` exits 0 for
an intact bundle even when the verdict is FAIL or UNKNOWN. It exits 2 for invalid
input and 3 for an integrity warning.

| `verify` exit | Meaning |
| --- | --- |
| 0 | PASS: all declared checks passed with evidence |
| 1 | FAIL: at least one check failed with evidence, even if the run was incomplete |
| 2 | Invalid input or invocation |
| 3 | UNKNOWN or no trustworthy result |

A PASS covers the reviewed checks only. A valid plan does not prove that its
criteria are complete. Missing requirements remain missing when every check passes.

Finalized runs contain `receipt.txt`, `receipt.json`, `evidence-manifest.json`, and any
captured artifacts. `inspect` checks integrity without rerunning the app. For new runs from this
source, receipt schema v5 requires `receipt.txt` to be a regular file whose UTF-8 bytes
match the JSON receipt's text rendering. Historical v2–v4 bundles can be inspected
with only the JSON receipt, manifest, and referenced artifacts.

Default observations record outcomes and step locations. New assertion diagnostics
omit expected values and page contents. Screenshots and traces remain opt-in library
captures. Hashes detect inconsistent changes. Someone who can rewrite the whole bundle
can also recompute its hashes.

## Ecosystem

The MCP server and GitHub Action postdate the v0.2.0 demo checkout. From a checkout
that includes them, install the optional stdio server with `python -m pip install ".[mcp]"`.
See [Claude Code, Codex and Antigravity configuration](adapters/README.md) and the
[minimal GitHub Action workflow](docs/ECOSYSTEM.md#composite-github-action).
Run only reviewed plans and apps. Use `contents: read` for checkout and add
`pull-requests: write` only for optional comments. Evidence upload is opt-in.

### Platforms

The [platform tier](docs/MULTIPLATFORM.md) depends on how the agent calls DoneWitness.
Tier A means automatic local calls via MCP or a skill.
Tier B uses remote MCP, a tunnel or confirmation for each run.
Tier C uses [manual plan and receipt templates](adapters/tier-c/README.md).
You verify and inspect locally. There is no live verification in the chat.

The [Phase 1 checks](docs/STAGE1_MCP_TESTS.md) passed through the Python MCP
client. Codex and Antigravity CLI listed the configured server. Claude Code was
unavailable. All three are **protocol-level verified, client end-to-end UNVERIFIED**.
Automatic calls and per-run prompts remain untested.

The [Gemini CLI extension](adapters/gemini-cli/README.md) and
[DeepSeek developer wrapper](adapters/deepseek/README.md) use the same
local server. [Phase 3 checks](docs/STAGE3_TESTS.md) validated and installed the extension on Gemini CLI 0.71.1 (MCP server
Connected) and exercised PASS and FAIL with simulated DeepSeek calls.
Gemini in-session calls and the live DeepSeek API remain **UNVERIFIED**.
The DeepSeek consumer app uses the Tier C templates.

The [WorkBuddy skill package](adapters/workbuddy/README.md) includes the
same stdio configuration. [Phase 4 checks](docs/STAGE4_TESTS.md) verified
the configuration and local MCP protocol with Python. WorkBuddy local and
cloud modes remain **UNVERIFIED**. Use Tier C until the live checks pass.

## Boundaries and details

Direct mode executes the application with your user permissions. Optional Docker
mode reduces exposure but is not a hostile-code security guarantee. This release
stays focused on locally runnable web apps and a CLI.

- [Plan v3 assertions and compatibility](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/PLANS.md)
- [CLI reference, Docker, revisions, and troubleshooting](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/CLI_REFERENCE.md)
- [CI and machine-readable output](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/CI.md)
- [Security and privacy](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/SECURITY_AND_PRIVACY.md)
- [Acceptance criteria](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/V0_2_PLAN.md) · [Architecture](https://github.com/Drippinblood333/DoneWitness/blob/main/docs/ARCHITECTURE.md)
- [Contributing](https://github.com/Drippinblood333/DoneWitness/blob/main/CONTRIBUTING.md) · [Security reporting](https://github.com/Drippinblood333/DoneWitness/blob/main/SECURITY.md)

Trying this on a real app? [Share a small, reproducible issue](https://github.com/Drippinblood333/DoneWitness/issues)
with the expected behavior and a redacted result. Useful failures and unclear UNKNOWNs
are especially welcome. Keep private data and vulnerability details out of public issues.

Licensed under [Apache-2.0](https://github.com/Drippinblood333/DoneWitness/blob/main/LICENSE).
