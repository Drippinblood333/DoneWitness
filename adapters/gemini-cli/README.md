# DoneWitness for Gemini CLI

The [extension manifest](gemini-extension.json) starts a local stdio server
and loads [GEMINI.md](GEMINI.md). On Gemini CLI 0.71.1 the manifest
validated, the extension installed and enabled, and `gemini mcp list`
reported the server Connected. Prompts and in-session calls remain
**UNVERIFIED**. Record them in the
[Phase 3 checks](../../docs/STAGE3_TESTS.md). Tier A requires observed automatic
local calls after setup. Confirmation on every run means Tier B.

## Operator setup

Target DoneWitness commit `8dc8fc31b992e145074c98a4f2ba5886860034db` with
`[mcp]`. The published v0.2.0 predates MCP. `validate_plan` accepts Plan
v1–v3. `verify` runs v2/v3 and returns summary v1 with receipt v5.
`inspect_run` checks receipts v2–v5.

From a checkout containing the extension, activate a Python 3.12–3.14
virtual environment at `.venv` and run

```sh
python -m pip install -e ".[mcp]"
python -m playwright install --only-shell chromium
donewitness validate --plan examples/expenses.plan.json
```

Review the [plan](../../examples/expenses.plan.json), [app](../../examples/expenses_app.py)
and manifest. Compare the digest with the [reviewed value](../../docs/STAGE1_MCP_TESTS.md#protocol-results).
Replace **every** `/work/DoneWitness` in the manifest with the absolute
checkout path and adjust both executables if necessary. Keep `--app-command`
last. The remaining arguments are fixed by the operator. Use a trusted
workspace and environment without secrets. The app runs with the server
user's permissions. See the [MCP boundaries](../../docs/ECOSYSTEM.md#local-mcp-server).

## Install one copy

From the checkout root, install the configured directory in a terminal.

```sh
gemini extensions install "$PWD/adapters/gemini-cli"
gemini extensions list
```

For a reviewed GitHub distribution with the configured manifest and
`GEMINI.md` at its **repository root**, substitute its URL in
`gemini extensions install https://github.com/OWNER/EXTENSION-REPO`.
This checkout stores the extension in a subdirectory, so use the local
command here. See the [Gemini CLI extension reference](https://geminicli.com/docs/extensions/reference/).

Restart Gemini CLI and check that all three tools are visible. Ask it to
verify `examples/expenses.plan.json` with the reviewed digest and inspect
a fresh run. For the failure control, append `"--fault", "fake-save"` to
the app arguments, update the installed copy and restart. Use a new run
directory and the same plan. Expect PASS then FAIL on `AC-PERSISTENCE`.
