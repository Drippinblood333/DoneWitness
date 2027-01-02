# Local MCP adapters

| Entry point | Setup and verification |
| --- | --- |
| Claude Code, Codex and Antigravity | [Local configuration snippets](#install) and [Phase 1 results](../docs/STAGE1_MCP_TESTS.md) |
| [Gemini CLI extension](gemini-cli/README.md) | Validated, installed and MCP-connected on Gemini CLI 0.71.1. In-session calls **UNVERIFIED**. |
| [DeepSeek developer API](deepseek/README.md) | [Phase 3 mock runs](../docs/STAGE3_TESTS.md) used real local MCP. Live API **UNVERIFIED**. |
| [WorkBuddy skill package](workbuddy/README.md) | [Phase 4 checks](../docs/STAGE4_TESTS.md) verified configuration and local stdio with Python. Local and cloud client modes **UNVERIFIED**. Tier C. |
| [Tier C plan and receipt templates](tier-c/README.md) | Manual handoff without MCP, including the DeepSeek consumer app. |

The snippets, extension, developer example and plugin configure the same
DoneWitness stdio server for the
[expense app](../examples/expenses_app.py) and [Plan v3](../examples/expenses.plan.json).
Review both files and the launch command first. The app runs directly with the
server user's permissions. Use a trusted workspace without credentials.

## Compatibility

For the three snippets, target DoneWitness commit `<reviewed-commit-SHA>` with `[mcp]`. The
[test record](../docs/STAGE1_MCP_TESTS.md) pins the exact core commit checked.
The published v0.2.0 predates MCP.

- `validate_plan` accepts Plan v1–v3. `verify` executes v2/v3 and returns
  summary v1 with a new v5 receipt.
- `inspect_run` checks receipts v2–v5. An intact FAIL also inspects with exit 0.
- See the [tool contracts](../docs/MULTIPLATFORM.md#public-contracts) for exit
  codes, error handling and the difference between UNKNOWN and an integrity error.

## Install

From the checkout root, with a Python 3.12–3.14 virtual environment activated
at `.venv`, run

```sh
python -m pip install -e ".[mcp]"
python -m playwright install --only-shell chromium
python scripts/mcp_stage1_check.py
```

**Replace every `/work/DoneWitness` placeholder** with the checkout's absolute
path. Adjust the two executable paths if your environment lives elsewhere.
Merge the named entry into the appropriate file, preserving existing servers.

| Client | Snippet and install location | Observed with the client |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/mcp) | [Project `.mcp.json`](claude-code/.mcp.json) at the workspace root | Client unavailable. JSON checked with Python only. |
| [Codex](https://developers.openai.com/codex/mcp/) | [TOML table](codex/config.toml) in `~/.codex/config.toml` or `$CODEX_HOME/config.toml` | 0.180.0 listed the configured server and showed its stdio arguments. |
| [Antigravity](https://developers.google.com/workspace/guides/configure-mcp-servers) | [JSON entry](antigravity/mcp_config.json) in `~/.gemini/config/mcp_config.json` | CLI 1.5.18 listed and added the server without login. |

For all three, **protocol-level verified, client end-to-end UNVERIFIED**.
Only the Python MCP client discovered and called the tools. No tier is assigned.

## Use the expense example

Keep `--app-command` last. All following arguments belong to the app. If port
8765 is busy, change the port in `--base-url` and append `"--port", "8766"`
to the app arguments for port 8766. Restart the server after configuration changes.

1. Call `validate_plan` with `{"plan":"examples/expenses.plan.json"}`. Compare
   its digest with the [reviewed digest](../docs/STAGE1_MCP_TESTS.md#protocol-results).
2. Call `verify` with the same `plan`, the reviewed digest as `expected_digest`
   and a fresh `run_dir` such as `.donewitness/working`.
3. Call `inspect_run` with that `run_dir`. Expect PASS. To reproduce the
   persistence failure, append `"--fault", "fake-save"` to the configured app
   arguments, restart the server and repeat with a new directory. Expect FAIL.

See [local MCP operation](../docs/ECOSYSTEM.md#local-mcp-server) for workspace
restrictions and [Phase 1 results](../docs/STAGE1_MCP_TESTS.md) for the full check.
