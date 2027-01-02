# Phase 3 local test record

**2027-01-02 UTC** · Linux · Python 3.12.3 · MCP Python SDK 2.4.1 ·
Playwright 1.66.1 with cached Chromium headless shell. The core was unchanged
from DoneWitness `8dc8fc31b992e145074c98a4f2ba5886860034db`.

The [Gemini CLI manifest](../adapters/gemini-cli/gemini-extension.json)
parsed successfully. The [DeepSeek example](../adapters/deepseek/example.py)
used simulated model calls with real stdio MCP, loopback HTTP and browser
execution. The extension was later validated, installed and MCP-connected
on Gemini CLI 0.71.1 (see below). **In-session Gemini calls and the live
DeepSeek API remain UNVERIFIED.** No tier is assigned to either developer
integration.

## Local commands and results

Run from the checkout root. There was no existing virtual environment.
`python3 -m venv .venv` and `source .venv/bin/activate` succeeded (0).
Installation needed package index access, and browser checks needed permission
to open loopback sockets. The initial restricted install and Phase 1 run each
exited 1. Both succeeded on retry with those permissions.

| Command | Exit | Observation |
| --- | --- | --- |
| `python -m pip install -e ".[dev,mcp]"` | 0 | Existing development and MCP extras installed |
| `donewitness validate --plan examples/expenses.plan.json` | 0 | Valid Plan v3 with three criteria and the digest below |
| `python -m json.tool adapters/gemini-cli/gemini-extension.json` | 0 | Valid JSON |
| `python adapters/deepseek/example.py --mock` | 0 | Valid (0), verified PASS (0), inspected PASS with integrity OK (0) |
| `python adapters/deepseek/example.py --mock --fault fake-save` | 1 | Valid (0), verified FAIL (1), inspected FAIL with integrity OK (0) |
| `python scripts/mcp_stage1_check.py` | 0 | Independent MCP controls passed, including the three negative checks below |
| `pytest` | 0 | 364 passed, 10 skipped. Nine required Docker CLI and one required PyYAML. |
| `ruff check .` | 0 | Passed |
| `mypy src tests` | 0 | 48 files passed |
| `mypy adapters/deepseek/example.py` | 0 | Passed after correcting type annotations |

The skipped Action metadata test passed separately (0) using system PyYAML.
The nine Docker checks remain **UNVERIFIED**.

```sh
PYTHONPATH="$VIRTUAL_ENV/lib/python3.12/site-packages:/usr/lib/python3/dist-packages" \
  pytest tests/test_github_action.py::test_action_metadata_and_order
```

## Expense evidence

Both mock runs pinned the same [reviewed plan](../examples/expenses.plan.json)
in `validate_plan` and `verify`. Both inspections returned the same digest.

```text
sha256:a77ba00a1060193f2c9453940515921e46f2bbcebfedf0c02cb3dfb5b0dcf077
```

Both runs completed with summary v1, receipt v5 and no drift warning.
`AC-VALIDATION` and `AC-TOTAL` passed in both. Only `AC-PERSISTENCE` failed
under `fake-save`. The final local bundles are under `.donewitness/` in
`deepseek-72baa2aac784424982080401fcbafaeb` (working) and
`deepseek-975c2091c2a041ebb4e051a7201b52b4` (fault). Reruns use fresh paths.

The [Phase 1 script](../scripts/mcp_stage1_check.py) separately observed
a digest mismatch (2) without startup or a run directory, a failing startup
with verified UNKNOWN (3), and an edited copy of v5 `receipt.txt` with
integrity error (3) and no verdict. These controls used the Python MCP
client. They remain open for both live integrations.

## Additional local checks

Inline Python assertions exited 0 for each of the following checks.

- The Gemini context file exists and the parsed `mcpServers` entry equals
  the [Antigravity configuration](../adapters/antigravity/mcp_config.json).
- The [documented definitions](../adapters/deepseek/README.md) equal `TOOLS`.
  The running server's `tools/list` matched all names, properties, required
  fields and types. An initial standalone piped probe stalled and was
  terminated (143). The successful check used the example's stdio session.
- A mock MCP client received zero requests for a wrong tool name, extra
  command argument, changed run path or null digest.
- With HTTPS and MCP both stubbed, four Chat Completions requests paired
  tool messages by ID. Request bodies excluded a dummy credential and an
  absolute receipt path. JSON text fallback worked. Simulated final PASS
  prose left the inspected FAIL exit code at 1.

## Independent live checks to fill in

Maintainer check, 2027-01-02, Gemini CLI 0.71.1 on this Linux host:
`gemini extensions validate adapters/gemini-cli` exited 0. A copy of the
extension with the `/work/DoneWitness` placeholders replaced by this
checkout's path installed and enabled successfully
(`gemini extensions install <copy> --consent`, exit 0), and
`gemini mcp list` reported the `donewitness` stdio server **Connected**
(exit 0). The extension was uninstalled afterwards, restoring the prior
state (no extensions installed). In-session model use remains
**UNVERIFIED**: a non-interactive `gemini -p` call was refused because
manual authorization is required and the stored OAuth session had expired.
No re-authorization was attempted. No real DeepSeek API request or key
was used. DeepSeek consumer access remains **UNVERIFIED** and the consumer
workflow stays [Tier C](../adapters/tier-c/README.md).

Record commands, dates, versions, execution mode, prompts and evidence
references for the [rollout criteria](MULTIPLATFORM.md#rollout-and-acceptance).
Keep secrets and raw evidence out of this record.

| Observation | Gemini CLI | DeepSeek developer API |
| --- | --- | --- |
| Date, client/model, core commit, setup and command | UNVERIFIED | UNVERIFIED |
| Extension installation or API access, three tools available | Installed/enabled, MCP Connected (0.71.1); in-session tool list UNVERIFIED | UNVERIFIED |
| Working PASS (0), inspection OK (0), digest and receipt | UNVERIFIED | UNVERIFIED |
| Same digest, fake-save FAIL (1), inspection OK (0) | UNVERIFIED | UNVERIFIED |
| Startup failure UNKNOWN (3) | UNVERIFIED | UNVERIFIED |
| Digest mismatch (2), no startup | UNVERIFIED | UNVERIFIED |
| Edited receipt copy (3), no trusted verdict | UNVERIFIED | UNVERIFIED |
| Fixed command boundary, prompts, automatic calls and resulting tier | UNVERIFIED | UNVERIFIED |
