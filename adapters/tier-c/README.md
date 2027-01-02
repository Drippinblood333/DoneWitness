# Tier C manual templates

The AI drafts a plan. You run the deterministic CLI locally. **No live
verification takes place in the chat.** A pasted summary cannot establish
receipt integrity. Keep the original bundle local.

**Compatibility** — Target DoneWitness commit `<reviewed-commit-SHA>` with
CLI `validate`, `verify` and `inspect`, [Plan v3](../../docs/PLANS.md) and
receipt v5. The [local test record](../../docs/TIER_C_TEMPLATE_TESTS.md)
pins the tested core. Use a [source installation with Chromium](../../docs/CLI_REFERENCE.md#development-status).
No MCP setup is needed.

## Four steps

1. **Draft.** Copy the full plan prompt ([English](plan-prompt.en.md) ·
   [中文](plan-prompt.zh-CN.md)). Replace the bracketed inputs with the app's
   required behavior, paths and known selectors. Paste it into the AI app.
   Use synthetic data and keep secrets out of chat.
2. **Review and freeze.** Save the JSON alone as `plan.json` in UTF-8.
   Resolve every `TODO`. Confirm selectors and check each action and
   assertion against your requirements. Freeze the criteria before
   implementation and keep them fixed through repairs. For a ready-to-run
   example, use the [completed expense plan](examples/expenses.plan.json).
3. **Run locally.** From the checkout root in a POSIX shell, run the example
   below one command at a time. For your app, replace the first line with
   `plan=plan.json`, adjust the loopback URL and put your reviewed start
   command after `--app-command`, the final CLI option. The app runs
   with your permissions. Use a free port and a fresh run directory.

   ```sh
   plan=adapters/tier-c/examples/expenses.plan.json
   run=.donewitness/tier-c-demo
   donewitness validate --plan "$plan"
   ```

   Stop on validation errors. Save the reviewed digest before implementation
   and compare it on every rerun. Validation checks format
   only and can accept unresolved placeholders. Once the app is ready to test,
   let `verify` start it. Record its exit code immediately and inspect the
   resulting bundle even on FAIL or UNKNOWN.

   ```sh
   donewitness verify --plan "$plan" --base-url http://127.0.0.1:8765 --run-dir "$run" --app-command python examples/expenses_app.py
   echo "verify exit code $?"
   donewitness inspect --run-dir "$run"
   echo "inspect exit code $?"
   cat "$run/receipt.txt"
   ```

   [Exit codes](../../docs/CLI_REFERENCE.md#inspection-and-exit-codes) for
   `verify` are 0 PASS, 1 FAIL, 2 invalid input or invocation, and 3 UNKNOWN
   or no trustworthy result. `inspect` exits 0 for an intact bundle even
   on FAIL, 2 for invalid input and 3 for an integrity warning.
   Compare the receipt's `Plan` digest with the saved digest.
   The `Manifest` hash printed by `inspect` covers a different file.
4. **Paste back.** Fill the whole receipt form ([English](receipt-pasteback.en.md) ·
   [中文](receipt-pasteback.zh-CN.md)) from the run and paste it into chat.
   Leave the verdict blank on a digest mismatch, failed inspection or missing
   trusted result. Include warnings and relative evidence paths only, keeping
   raw artifacts private. After repairs, repeat step 3 in a new directory.
   See the [worked FAIL example](examples/fake-save.receipt.md).

## Manual use by app

### DeepSeek consumer app

Manual only, no live verification. A consumer plugin or MCP entry point
remains **UNVERIFIED**. Developer API support does not imply app access.

### WorkBuddy

Manual only, no live verification. Local MCP reachability remains **UNVERIFIED**.

### ChatGPT App

Manual for most consumers, no live verification here. Local stdio cannot
connect directly. Free and Plus connector access remains **UNVERIFIED**.
See the [platform notes](../../docs/MULTIPLATFORM.md#platform-entry-points).

## 中文摘要

将[计划提示词](plan-prompt.zh-CN.md)填好后粘贴到应用。保存 JSON，补全所有 TODO，
在实现前审阅并冻结验收标准。按上面的命令在本地依次运行 `validate`、`verify` 和
`inspect`，核对计划摘要并记录退出码。完整性检查成功也可能保留 FAIL。
填写[回执摘要](receipt-pasteback.zh-CN.md)后贴回对话，修复后用新目录重新验证。
以上方式均为手动操作，客户端没有实时验证，粘贴的文字无法自证完整性。
