# Phase 4 local test record

**2027-01-02 UTC** · Linux · Python 3.12.3 · MCP Python SDK 2.4.1 ·
Playwright 1.66.1 with cached Chromium. The core was unchanged from
DoneWitness `b2448039b55ca3445ad97ad4e0732b56815af65c`.

The [WorkBuddy plugin](../adapters/workbuddy/README.md) passed local
configuration and protocol checks. The Python MCP client started the server
from the packaged [stdio configuration](../adapters/workbuddy/.mcp.json)
and exercised loopback HTTP and browser verification. **WorkBuddy local
and cloud modes remain UNVERIFIED.** The skill alone stays
[Tier C](../adapters/tier-c/README.md).

## Local commands and results

Run from the checkout root. `python3 -m venv .venv` and
`source .venv/bin/activate` succeeded (0). Neither `command -v codebuddy`
nor `command -v workbuddy` found a client (1 each).

| Command | Exit | Observation |
| --- | --- | --- |
| `python -m pip install -e ".[dev,mcp]"` | 0 | Existing development and MCP extras installed |
| `donewitness validate --plan examples/expenses.plan.json` | 0 | Valid Plan v3 with three criteria and the digest below |
| `python -m json.tool adapters/workbuddy/.workbuddy-plugin/plugin.json` | 0 | Valid JSON |
| `python -m json.tool adapters/workbuddy/.mcp.json` | 0 | Valid JSON |
| [Configuration check](#configuration-check) | 0 | Matching server entry and valid skill frontmatter |
| [Packaged server check](#packaged-server-check) | 0 | Both servers exposed all three tools and returned the expected results |
| `python scripts/mcp_stage1_check.py` | 0 | Independent MCP controls passed, including all three negative checks |
| `pytest` | 0 | 364 passed, 10 skipped. Nine required Docker CLI and one required PyYAML. |
| `ruff check .` | 0 | Passed |
| `mypy src tests` | 0 | 48 files passed |

The skipped Action metadata test passed separately (0) using system PyYAML.
The nine Docker checks remain **UNVERIFIED**.

```sh
PYTHONPATH="$VIRTUAL_ENV/lib/python3.12/site-packages:/usr/lib/python3/dist-packages" \
  pytest tests/test_github_action.py::test_action_metadata_and_order
```

## Expense evidence

Both runs pinned the [reviewed plan](../examples/expenses.plan.json) in
`validate_plan` and `verify`. Both inspections returned the same digest.

```text
sha256:a77ba00a1060193f2c9453940515921e46f2bbcebfedf0c02cb3dfb5b0dcf077
```

| App | `validate_plan` | `verify` | `inspect_run` |
| --- | --- | --- | --- |
| Working | Valid (0) | Verified PASS (0) | Integrity OK, PASS (0) |
| `--fault fake-save` | Valid (0) | Verified FAIL (1) | Integrity OK, FAIL (0) |

Both runs completed with summary v1, receipt v5 and no drift warning.
`AC-VALIDATION` and `AC-TOTAL` passed in both. Only `AC-PERSISTENCE` failed
under `fake-save`. The local bundles are under `.donewitness/` in
`workbuddy-working-c555c82b26ab460f8a51dbbd78591988` and
`workbuddy-fake-save-4956751e20494306aa0bfe8166717c94`. Reruns use fresh paths.

The [Phase 1 script](../scripts/mcp_stage1_check.py) separately observed
a digest mismatch (2) without startup or a run directory, a failing startup
with verified UNKNOWN (3), and an edited copy of v5 `receipt.txt` with
integrity error (3) and no verdict. These controls used the Python MCP
client in a temporary workspace.

## Configuration check

System PyYAML 6.0.1 parsed the [skill](../adapters/workbuddy/skills/donewitness-verify/SKILL.md).
The parsed server entry matched the [Claude Code snippet](../adapters/claude-code/.mcp.json)
before path substitution. WorkBuddy's own plugin validator remains **UNVERIFIED**.

```sh
/usr/bin/python3 - <<'PY'
import json
from pathlib import Path
import yaml

root = Path("adapters/workbuddy")
def server(path):
    return json.loads(path.read_bytes())["mcpServers"]["donewitness"]

assert server(root / ".mcp.json") == server(Path("adapters/claude-code/.mcp.json"))
skill = root / "skills/donewitness-verify/SKILL.md"
start, header, body = skill.read_text(encoding="utf-8").split("---\n", 2)
assert not start and body.strip()
meta = yaml.safe_load(header)
assert meta["name"] == skill.parent.name and meta["description"].strip()
print(yaml.__version__, meta)
PY
```

## Packaged server check

With loopback port 8765 free, replace the placeholders in memory and start
a fresh stdio server for each case. Only the second launch adds the fault
arguments. The Phase 1 helper checks each tool's status and exit code.

```sh
python - <<'PY'
import asyncio
import json
from pathlib import Path
from uuid import uuid4

import mcp
from scripts.mcp_stage1_check import DIGEST, PLAN, check_call

config = Path("adapters/workbuddy/.mcp.json").read_text(encoding="utf-8")
server = json.loads(config.replace("/work/DoneWitness", str(Path.cwd())))["mcpServers"]["donewitness"]
assert server["type"] == "stdio"
reviewed = {"plan": PLAN, "expected_digest": DIGEST}
receipt = {"plan_digest": DIGEST, "receipt_schema_version": 5}

async def exercise():
    for case, verdict, code in [("working", "PASS", 0), ("fake-save", "FAIL", 1)]:
        run = {"run_dir": f".donewitness/workbuddy-{case}-{uuid4().hex}"}
        extra = [] if case == "working" else ["--fault", "fake-save"]
        params = mcp.StdioServerParameters(command=server["command"], args=server["args"] + extra)
        async with mcp.stdio_client(params) as streams, mcp.ClientSession(*streams) as client:
            await client.initialize()
            names = {t.name for t in (await client.list_tools()).tools}
            assert names == {"validate_plan", "verify", "inspect_run"}
            await check_call(client, "validate_plan", reviewed, status="valid", exit_code=0,
                             schema_version=3, criteria_count=3, plan_digest=DIGEST)
            await check_call(client, "verify", {**reviewed, **run}, status="verified",
                             exit_code=code, verdict=verdict, completed=True,
                             output_schema_version=1, plan_drift_warning=None,
                             criteria=[{"id": "AC-VALIDATION", "verdict": "PASS"},
                                       {"id": "AC-TOTAL", "verdict": "PASS"},
                                       {"id": "AC-PERSISTENCE", "verdict": verdict}], **receipt)
            await check_call(client, "inspect_run", run, status="inspected", exit_code=0,
                             integrity="OK", verdict=verdict, **receipt)

asyncio.run(exercise())
PY
```

## Independent live checks to fill in

Record commands, dates, versions, prompts and evidence references for each
mode against the [rollout criteria](MULTIPLATFORM.md#rollout-and-acceptance).
Keep secrets and raw evidence out of this record. Retain Tier C until the
live checks pass. Tier A requires automatic local stdio calls after
setup. A working call with per-call confirmation is Tier B.

| Observation | WorkBuddy local mode | WorkBuddy cloud mode |
| --- | --- | --- |
| Date, client/model, core commit, setup and command | UNVERIFIED | UNVERIFIED |
| Plugin validation, installation and skill discovery | UNVERIFIED | UNVERIFIED |
| Manual plan and receipt handoff | UNVERIFIED | UNVERIFIED |
| Local stdio reachability and three tools available | UNVERIFIED | UNVERIFIED |
| Working PASS (0), inspection OK (0), digest and receipt | UNVERIFIED | UNVERIFIED |
| Same digest, fake-save FAIL (1), inspection OK (0) | UNVERIFIED | UNVERIFIED |
| Startup failure UNKNOWN (3) | UNVERIFIED | UNVERIFIED |
| Digest mismatch (2), no startup | UNVERIFIED | UNVERIFIED |
| Edited receipt copy (3), no trusted verdict | UNVERIFIED | UNVERIFIED |
| Fixed command boundary, prompts, automatic calls and resulting tier | UNVERIFIED | UNVERIFIED |
