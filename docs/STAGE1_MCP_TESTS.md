# Phase 1 local MCP test record

**2027-01-01 UTC** · Ubuntu 24.04.5 LTS, x86_64 · Python 3.12.3 · MCP Python
SDK 2.4.1 · Playwright 1.66.1 with Chromium headless shell build 1260.
The verification core was unchanged from DoneWitness commit
`552bfae5ba9fea0bbf8392dc47ddcfab12df4549` with `[mcp]`.

**Protocol checks passed.** The Python client launched `donewitness-mcp` over
stdio. No named agent client made a tool call. The per-client discovery,
execution and prompt requirements in [Phase 1](MULTIPLATFORM.md#rollout-and-acceptance)
remain open. No Tier A or B claim follows from a configuration listing.

## Protocol results

The reviewed [expense plan](../examples/expenses.plan.json) was Plan v3
with three criteria. Both app runs supplied the same canonical digest as
`expected_digest`. Both verification summaries and both inspections returned it.

```text
sha256:a77ba00a1060193f2c9453940515921e46f2bbcebfedf0c02cb3dfb5b0dcf077
```

| Check | Observed result | Tool `exit_code` |
| --- | --- | --- |
| Parse all [snippets](../adapters/README.md) with Python | Matching local command and arguments | — |
| MCP `list_tools` | Exactly `validate_plan`, `verify`, `inspect_run` | — |
| `validate_plan` | `valid`, v3, three criteria, digest above | 0 |
| `verify` working [app](../examples/expenses_app.py) | `verified`, PASS on all criteria | 0 |
| `inspect_run` working | `inspected`, integrity OK, PASS | 0 |
| `verify` with `--fault fake-save` | `verified`, FAIL on `AC-PERSISTENCE` only | 1 |
| `inspect_run` fake-save | `inspected`, integrity OK, FAIL | 0 |
| `verify` with mismatched `expected_digest` | `input_error`, no verdict, startup marker or run directory | 2 |
| `verify` with matching digest and failing startup | `verified`, UNKNOWN, incomplete run, startup marker present | 3 |
| `inspect_run` after appending a line to a copy of v5 `receipt.txt` | `integrity_error`, no verdict | 3 |

The startup command writes a marker and exits 1 before serving HTTP. Using it
for both digest checks shows whether execution began. For the edit check the
script copies the entire working bundle and changes only its text receipt.
All new runs returned summary v1 and receipt v5.

## Reproduce the protocol checks

From the checkout root in a fresh virtual environment, run

```sh
python -m pip install -e ".[dev,mcp]"
python -m playwright install --only-shell chromium
donewitness validate --plan examples/expenses.plan.json
python scripts/mcp_stage1_check.py
```

The browser was already cached here. The [script](../scripts/mcp_stage1_check.py)
uses a temporary workspace, copies the plan and app, selects free loopback
ports and removes the workspace and bundles on exit. It needs permission to
bind locally and launch Chromium. The script exited **0**. Unexpected results
fail the script even when the tool itself returned 0.

## Client checks

Each client is **protocol-level verified, client end-to-end UNVERIFIED**.
No model run, credentials or per-call approval decisions were involved.

| Client | Configuration evidence | Still unverified |
| --- | --- | --- |
| Claude Code | Unavailable. Python parsed the project JSON only. | Client loading, tool discovery, calls and prompts |
| Codex CLI 0.180.0 | `list` showed `donewitness` enabled. `get` showed stdio, the executable and the expected arguments. | Tool discovery, calls and prompts in Codex |
| Antigravity CLI 1.5.18 | Without login, `list` showed the enabled stdio entry from the snippet. `add` succeeded and `list` showed the same command again. | Tool discovery, calls and prompts in Antigravity |

The configuration commands below exited 0. Run from the checkout root.
Each subshell uses a disposable configuration directory. The binaries here
were in `~/.local/bin`.

```sh
export PATH="$HOME/.local/bin:$PATH"
(
  set -e
  config_dir=$(mktemp -d "$PWD/.venv/codex.XXXXXXXX")
  trap 'rm -rf -- "$config_dir"' EXIT
  export CODEX_HOME="$config_dir"
  sed "s|/work/DoneWitness|$PWD|g" adapters/codex/config.toml > "$CODEX_HOME/config.toml"
  codex --version
  codex mcp list
  codex mcp get donewitness
)
(
  set -e
  config_dir=$(mktemp -d)
  trap 'rm -rf -- "$config_dir"' EXIT
  export HOME="$config_dir"
  mkdir -p "$HOME/.gemini/config"
  sed "s|/work/DoneWitness|$PWD|g" adapters/antigravity/mcp_config.json > "$HOME/.gemini/config/mcp_config.json"
  agy --version
  agy mcp list
  agy mcp add donewitness -- "$PWD/.venv/bin/donewitness-mcp" \
    --workspace-root "$PWD" --base-url http://127.0.0.1:8765 \
    --app-command "$PWD/.venv/bin/python" examples/expenses_app.py
  agy mcp list
)
```

## Repository checks

- `pytest` exited 0 with 364 passed and 10 skipped. Nine tests required
  the unavailable Docker CLI. One GitHub Action metadata test required PyYAML,
  absent from the virtual environment. It passed separately using the system
  PyYAML 6.0.1 with the command below.
- `ruff check .`, `mypy src tests` and `mypy scripts/mcp_stage1_check.py`
  all exited 0.

```sh
PYTHONPATH="$VIRTUAL_ENV/lib/python3.12/site-packages:/usr/lib/python3/dist-packages" \
  pytest tests/test_github_action.py::test_action_metadata_and_order
```
