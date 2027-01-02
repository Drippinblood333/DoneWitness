# Phase 2 Tier C manual template test record

**2027-01-02 Beijing time** · Ubuntu 24.04.5 LTS, x86_64 · Python 3.12.3 ·
Playwright 1.66.1 with cached Chromium headless shell build 1260.
The CLI and [expense app](../examples/expenses_app.py) were unchanged from
DoneWitness commit `d6f33f5fb9145ebd5be9a606b3128eded862cfe2`. The receipts
record a dirty worktree because the pack was in progress.

**Local CLI checks passed. Client use remains UNVERIFIED.** No real DeepSeek
consumer app, WorkBuddy or ChatGPT App was used. The [manual templates](../adapters/tier-c/README.md)
were exercised locally only. No client generated the draft, received a
pasteback or called a tool. Pasted text cannot establish receipt integrity.

## Template checks

The local draft follows the persistence criterion in the
[maintained plan](../examples/expenses.plan.json). Save Book for 9.99, check
the “Saved” message, revisit `/` in the same browser context and require
exactly one row with the text `Book: 9.99`. Both occurrences of
`TODO_EXPENSE_ROW` were replaced with `#expenses li` after checking the app.
The [completed Plan v3](../adapters/tier-c/examples/expenses.plan.json) stayed
fixed for every run. Validation and each v5 receipt agreed on the plan digest.

```text
sha256:ad6e61386d0df9b576b0927e8acfbbf589f3acad70c65ff3a8030f8f57548c3a
```

Both language prompts listed the eight documented step types. The JSON
shapes in both prompts validated after replacing `TODO_RESULT` with `#save`
(format checks only). Both blank forms had eight empty fields, including
the verdict, and required separate local verification and inspection.
The [worked FAIL summary](../adapters/tier-c/examples/fake-save.receipt.md)
matches the faulty run's verdict, digest, criterion, reason, evidence
reference and limitations. The original bundles are local run artifacts
and are excluded from the pack.

## CLI results

| Command | Observed result | Exit |
| --- | --- | --- |
| `validate` | Plan v3, one criterion, valid format | 0 |
| `verify` working app | PASS, all eight browser steps completed | 0 |
| `inspect` working | PASS, `Integrity: OK`, receipt v5 | 0 |
| `verify` with app arguments `--fault fake-save` | FAIL, `AC-PERSISTENCE` failed at step 7 | 1 |
| `inspect` fake-save | FAIL, `Integrity: OK`, receipt v5 | 0 |

The faulty app reached “Saved” but failed `assert_count` on `#expenses li`
after navigation. Inspection preserved that failure. Its exit 0 describes
bundle integrity. The `Manifest` values below identify the inspected
manifests and may change on rerun.

| Run | Evidence manifest digest |
| --- | --- |
| Working | `sha256:aa9226495d886dabea73db65e52db4387787c51612f458e8705b0067513f74f8` |
| Fake save | `sha256:d7862803f7f851d4337a7a441f06c9a65b4549d676f1f512336ea588e949f452` |

## Reproduce the checks

From the checkout root, use a fresh virtual environment. This run used
cached wheels and confirmed that `donewitness.__file__` pointed into this
worktree's `src`. The MCP extra and PyYAML enabled optional repository tests.
Install Chromium with `python -m playwright install --only-shell chromium`
if missing. Allow local socket binding and Chromium startup.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,mcp]" PyYAML
```

Use fresh run directories and a free port 8765. Run each line separately
so the expected exit 1 does not prevent inspection.

```sh
donewitness validate --plan adapters/tier-c/examples/expenses.plan.json
donewitness verify --plan adapters/tier-c/examples/expenses.plan.json --base-url http://127.0.0.1:8765 --run-dir .donewitness/tier-c-pass --app-command python examples/expenses_app.py
donewitness inspect --run-dir .donewitness/tier-c-pass
donewitness verify --plan adapters/tier-c/examples/expenses.plan.json --base-url http://127.0.0.1:8765 --run-dir .donewitness/tier-c-fake-save --app-command python examples/expenses_app.py --fault fake-save
donewitness inspect --run-dir .donewitness/tier-c-fake-save
```

An initial attempt in a restricted sandbox could not create a socket
(`PermissionError` in the app log). The following commands returned
UNKNOWN (3, application exited before readiness) and UNKNOWN with
`Integrity: OK` (0), respectively. The working run above used a fresh
directory with loopback access. The [quickstart](../adapters/tier-c/README.md#four-steps)
also reproduced PASS (0) and intact inspection (0) in `.donewitness/tier-c-demo`.

```sh
donewitness verify --plan adapters/tier-c/examples/expenses.plan.json --base-url http://127.0.0.1:8765 --run-dir .donewitness/tier-c-working --app-command python examples/expenses_app.py
donewitness inspect --run-dir .donewitness/tier-c-working
```

## Repository checks

- `pytest` exited 0 with 365 passed and 9 skipped. The nine Docker tests
  required the unavailable Docker CLI.
- `ruff check .`, `mypy src tests` (48 files) and `git diff --check` exited 0.
