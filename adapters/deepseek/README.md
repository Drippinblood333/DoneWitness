# DeepSeek developer API

[example.py](example.py) translates DeepSeek Chat Completions function calls
to the local DoneWitness MCP server. The [Phase 3 checks](../../docs/STAGE3_TESTS.md)
used simulated model calls and real browser runs. **Live API use is UNVERIFIED.**
Tier A requires observing automatic local calls in a developer loop after
setup. Per-run confirmation means Tier B. The consumer app stays at
[Tier C](../tier-c/README.md) with manual handoff.

## Run the expense example

Target DoneWitness commit `8dc8fc31b992e145074c98a4f2ba5886860034db` with
`[mcp]`. The published v0.2.0 predates MCP. The wrapper uses only the Python
standard library. The separate server needs the MCP extra and Chromium.
From the checkout root in a Python 3.12–3.14 virtual environment, run

```sh
python -m pip install -e ".[mcp]"
python -m playwright install --only-shell chromium
donewitness validate --plan examples/expenses.plan.json
```

Review the [app](../../examples/expenses_app.py), [plan](../../examples/expenses.plan.json)
and launch arguments in `server()`. Compare the canonical digest to the
[reviewed digest](../../docs/STAGE1_MCP_TESTS.md#protocol-results) pinned in
the example. Use a trusted checkout without credentials. The app runs with
your permissions. The operator fixes the checkout root, free loopback port
and Python app argv before the first tool call. Only the operator's
`--fault fake-save` flag changes the app behavior.

```sh
python adapters/deepseek/example.py --mock
python adapters/deepseek/example.py --mock --fault fake-save
```

Mock mode needs no API key or external network. Each command prints the
three MCP results and retains a fresh bundle under `.donewitness/deepseek-*`.
Expect exit 0 for the working app and **exit 1** for the persistence fault.
Both bundles should inspect with exit 0.

For an optional **live** call, set `DEEPSEEK_API_KEY` privately in the
environment and replace `MODEL` with a tool-capable model available to you.
Run `python adapters/deepseek/example.py --live MODEL` with or without
`--fault fake-save`. This makes billable requests to DeepSeek. The prompt
includes relative plan and run paths and the reviewed digest. Tool messages
contain status, exit code, digest and, where present, verdict and integrity.
Keep absolute receipt paths, evidence and credentials local. The wrapper
omits the API key from the MCP process environment.

## Function definitions and dispatch

Send these [function definitions](https://api-docs.deepseek.com/guides/tool_calls/)
as `tools`. The MCP inputs allow an optional nullable digest. This example
pins it for both plan calls and rejects any deviation from the reviewed steps.

```json
[
  {
    "type": "function",
    "function": {
      "name": "validate_plan",
      "description": "Validate the reviewed plan and digest without execution.",
      "parameters": {
        "type": "object",
        "properties": {
          "plan": {"type": "string"},
          "expected_digest": {"anyOf": [{"type": "string"}, {"type": "null"}]}
        },
        "required": ["plan"],
        "additionalProperties": false
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "verify",
      "description": "Run the plan against the configured app in a fresh directory.",
      "parameters": {
        "type": "object",
        "properties": {
          "plan": {"type": "string"},
          "run_dir": {"type": "string"},
          "expected_digest": {"anyOf": [{"type": "string"}, {"type": "null"}]}
        },
        "required": ["plan", "run_dir"],
        "additionalProperties": false
      }
    }
  },
  {
    "type": "function",
    "function": {
      "name": "inspect_run",
      "description": "Check the recorded verdict and evidence integrity.",
      "parameters": {
        "type": "object",
        "properties": {"run_dir": {"type": "string"}},
        "required": ["run_dir"],
        "additionalProperties": false
      }
    }
  }
]
```

1. Initialize local stdio MCP (protocol `2025-11-25`). Request one function
   call per turn. Mock mode supplies the same `tool_calls` shape locally.
2. Decode `function.arguments` as JSON. Require the exact next function and
   approved arguments before issuing `tools/call`. Never interpret model text
   as a command or let it configure the server.
3. Read `structuredContent` or fall back to JSON in the first text block.
   Stop on errors. Append the entire assistant message and a
   `{"role":"tool","tool_call_id":"…","content":"…"}` message with the
   matching ID and JSON-encoded summary. Send the updated history on the
   next [chat completion](https://api-docs.deepseek.com/api/create-chat-completion/).
4. Inspect every verified run, including FAIL and UNKNOWN. Keep the local
   receipt references, criteria and drift warnings printed by the wrapper.
   Ignore model prose when deciding the outcome.

## Interpreting results

| Tool | Contract |
| --- | --- |
| `validate_plan` | Plan v1–v3. Exit 0 checks format and digest only. This example requires v3. |
| `verify` | Executes v2/v3. Only `verified` supplies a new verdict with summary v1 and receipt v5. PASS (0) requires a completed run with all criteria passing. An evidenced FAIL (1) takes precedence. Fix and rerun the same plan. Investigate UNKNOWN (3). |
| `inspect_run` | Supports receipts v2–v5. Require integrity OK (0), v5 for this run and matching verdict and digest. The wrapper preserves the verification exit code. |

Invalid input returns 2. Incomplete execution without a receipt, integrity
errors and wrapper failures return 3 without a confirmed result. Keep these
separate from a verified UNKNOWN. See the [tool contracts](../../docs/MULTIPLATFORM.md#public-contracts).
