# Ecosystem entry points

**Product decision for ecosystem milestone 3.** Support different models and applications
through two lightweight adapters, an optional local MCP server and a composite GitHub
Action. Both use the existing deterministic plan, verification and receipt checks for
locally runnable web apps. Neither uses a model to judge results. No hosted service or
new verifier is part of this decision.

This adds a second console entry point. The release contract tests and distribution
checks therefore require exactly both commands and preserve the existing core
dependency list. The optional SDK implements MCP negotiation, schemas and stdio framing.

## Local MCP server

Use a checkout containing these changes and a Python 3.12–3.14 virtual environment.
The published v0.2.0 examples predate these adapters. From the checkout root run

```bash
python -m pip install ".[mcp]"
python -m playwright install --only-shell chromium
donewitness-mcp --workspace-root "$PWD" --base-url http://127.0.0.1:8765 \
  --app-command python examples/greeting_app.py
```

The server waits for MCP messages on stdio. Normally the client starts it. Replace
`/work/DoneWitness` and the interpreter paths below with your absolute paths.
These are configuration examples for clients that launch a command with an argv
array. The local integration tests use the Python MCP client.

For [Claude Code](https://code.claude.com/docs/en/mcp) use a project `.mcp.json` entry.

```json
{
  "mcpServers": {
    "donewitness": {
      "type": "stdio",
      "command": "/work/DoneWitness/.venv/bin/donewitness-mcp",
      "args": ["--workspace-root", "/work/DoneWitness", "--app-command",
               "/work/DoneWitness/.venv/bin/python", "examples/greeting_app.py"]
    }
  }
}
```

For [Codex](https://developers.openai.com/codex/mcp/) the same command in `config.toml` is

```toml
[mcp_servers.donewitness]
command = "/work/DoneWitness/.venv/bin/donewitness-mcp"
args = ["--workspace-root", "/work/DoneWitness", "--app-command",
        "/work/DoneWitness/.venv/bin/python", "examples/greeting_app.py"]
```

| Tool | Example arguments | Result |
| --- | --- | --- |
| `validate_plan` | `{"plan":"examples/greeting.plan.json"}` | Format, criterion count and canonical `plan_digest` without starting the app |
| `verify` | `{"plan":"examples/greeting.plan.json","run_dir":".donewitness/greeting"}` | [CLI summary](CI.md), receipt paths, criterion verdicts, digest and any drift warning |
| `inspect_run` | `{"run_dir":".donewitness/greeting"}` | Receipt verdict, digests and integrity check without re-execution |

Pass the reviewed `sha256:…` string as `expected_digest` to either of the first two
tools to reject a mismatch before execution. Use Plan v2/v3 and a new or empty run
directory for verification. Read `structuredContent` first. SDKs without structured
results receive JSON text. Acceptance outcomes are normal results with `status`
`verified` and `verdict` PASS (0), FAIL (1) or UNKNOWN (3). Inspection exits 0
for an intact run even if its verdict was FAIL. Errors carry `input_error` (2),
`integrity_error` (3) or `incomplete` (3) without a trusted verdict.

**Review the plan, application code and command before allowing verification.**
The operator fixes the workspace (default startup directory), loopback URL
(default `http://127.0.0.1:8765`) and app argv at startup. Put `--app-command`
last. Omit it to disable execution. No tool accepts a shell command. Plan and run
paths resolve under the workspace, including symlink targets. Parent components
(`..`) and absolute paths outside it are rejected. These checks constrain tool
arguments only. The app runs directly in that directory with the server user's
permissions, environment and network access. Use a trusted workspace without
concurrent untrusted writers. Keep credentials out of it.

## Composite GitHub Action

For a minimal manual run on a trusted checkout of **this repository** containing
`action.yml`, add this workflow to your own repository.

```yaml
name: Verify greeting
on: workflow_dispatch
permissions:
  contents: read
jobs:
  acceptance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          persist-credentials: false
      - uses: ./
        id: witness
        with:
          plan: examples/greeting.plan.json
          app-command: '["python", "examples/greeting_app.py"]'
```

In a different repository, replace `./` with
`Drippinblood333/DoneWitness@<reviewed-commit-SHA>` once a commit containing the
Action is available. Check out your app and prepare its dependencies first.
The Action installs DoneWitness from its own directory and installs Chromium.
Set `working-directory` (default `.`) relative to the checkout and `plan` relative
to that directory. Both must resolve inside the checkout. Supply `app-command` as
a JSON string array, with no shell expansion. Set `base-url` for a different free
loopback origin and `python-version` to override `3.12`.

After CLI validation and verification the Action checks the bundle, writes a step
summary and exposes `verdict`, `receipt-path` (JSON) and `run-dir`. Paths refer to
the runner's temporary directory. Missing or inconsistent results leave the
public outputs empty. Reporting happens before the final check. Only a verified
PASS passes. FAIL, UNKNOWN, invalid input and integrity or execution errors fail.
Use `if: always()` on subsequent workflow steps that need outputs after failure.

- `upload-artifact: "true"` retains the checked run, including evidence, even on
  FAIL or UNKNOWN. This is off by default. Upload only after reviewing your data
  retention and access policy. An upload failure can also fail the job.
- For trusted `pull_request` jobs, set `comment: "true"` and grant
  `pull-requests: write` alongside `contents: read`. The default is off.
  [GitHub CLI](https://cli.github.com/manual/gh_api) uses the job token in the
  comment step to create or update the bot's `<!-- donewitness:verification -->`
  comment. It includes the result, up to 20 criterion IDs and verdicts, and
  receipt or artifact references. Use non-sensitive IDs. A missing CLI or a
  [read-only fork token](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#changing-the-permissions-in-a-forked-repository)
  can prevent posting. A warning preserves the summary and gate result.

Use disposable runners without unrelated secrets. Anyone able to change the app
or a local Action can run code on the runner. Never run untrusted PR code with
write permissions or use `pull_request_target` to bypass fork restrictions.
See [security and privacy](SECURITY_AND_PRIVACY.md).
