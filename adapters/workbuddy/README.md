# DoneWitness for WorkBuddy

The [plugin manifest](.workbuddy-plugin/plugin.json), [verification skill](skills/donewitness-verify/SKILL.md)
and [stdio configuration](.mcp.json) form one WorkBuddy Code plugin.
[Phase 4 checks](../../docs/STAGE4_TESTS.md) verified the configuration and
the local MCP protocol with a Python client. WorkBuddy local and cloud modes
remain **UNVERIFIED**. Use **Tier C** until the live checks pass.

The plugin manifest declares MIT for this adapter. The DoneWitness core
retains its [Apache-2.0 license](../../LICENSE).

## Operator setup

Target DoneWitness commit `<reviewed-commit-SHA>` with `[mcp]`. The
[test record](../../docs/STAGE4_TESTS.md) pins the tested core. The published
v0.2.0 predates MCP. `validate_plan` accepts Plan v1–v3. `verify` runs v2/v3
and returns summary v1 with receipt v5. This skill uses Plan v3.
`inspect_run` checks receipts v2–v5.

For the local plugin, activate a Python 3.12–3.14 virtual environment at
`.venv` and run from the checkout root

```sh
python -m pip install -e ".[mcp]"
python -m playwright install --only-shell chromium
donewitness validate --plan examples/expenses.plan.json
```

Review the [plan](../../examples/expenses.plan.json), [app](../../examples/expenses_app.py)
and startup command. Compare the digest with the [reviewed value](../../docs/STAGE4_TESTS.md#expense-evidence).
Replace **every** `/work/DoneWitness` in `.mcp.json` with the absolute
checkout path. Adjust both executable paths if necessary. Keep `--app-command`
last. Only the operator sets the arguments that follow. The app runs with the
server user's permissions. Use a trusted workspace and environment without
secrets. See the [MCP boundaries](../../docs/ECOSYSTEM.md#local-mcp-server).

## Install one copy

- **Local plugin.** Use the whole configured `adapters/workbuddy/` directory,
  including both hidden entries. From that directory, run `codebuddy plugin validate`.
  From the checkout root, load it for one session with
  `codebuddy --plugin-dir "$PWD/adapters/workbuddy"`. The
  [plugin API reference](https://www.tencentcloud.com/document/product/1316/84469)
  describes skill discovery and MCP startup when the plugin is enabled.
- **Skill only.** Copy `skills/donewitness-verify/` under `~/.workbuddy/skills/`
  so the file is `~/.workbuddy/skills/donewitness-verify/SKILL.md`, or upload
  the skill directory through the WorkBuddy skills UI. This supplies
  instructions only. Follow the [Tier C templates](../tier-c/README.md).

## Check each mode separately

In local mode, check for `/donewitness-verify` and all three tools. Ask
WorkBuddy to verify `examples/expenses.plan.json` with the reviewed digest
and inspect a fresh run. Expect PASS (0). For the failure control, append
`"--fault", "fake-save"` to the configured app arguments, restart and repeat
in a new directory with the same digest. Expect FAIL (1) on `AC-PERSISTENCE`.
Both inspections should return integrity OK (0).

In cloud mode or without local MCP, use the manual templates. Run the CLI
and inspect the receipt on your own machine. Pasted text cannot establish
integrity. Record reachability and prompts for each mode in the
[live checks](../../docs/STAGE4_TESTS.md#independent-live-checks-to-fill-in).
Tier A requires observed automatic local calls after setup. Confirmation
on every call means Tier B. Skill discovery alone stays Tier C.

## 中文摘要

WorkBuddy 技能包已提供，配置和本地 MCP 协议已通过 Python 客户端验证。
WorkBuddy 本地模式和云端模式的连通性及授权提示均未实测，目前按 Tier C 处理。
本地插件须由操作者替换路径并固定启动命令。云端或仅安装技能时，请使用
[手动模板](../tier-c/README.md)，在本机验证并检查回执。修复后沿用冻结的计划，
换新目录重跑。UNKNOWN 不能算通过。
