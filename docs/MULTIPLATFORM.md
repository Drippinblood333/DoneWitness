# Multi-platform architecture

**Decision.** Keep one model-independent verification core for locally runnable web
apps. Give each platform one thin adapter. Start with configuration for the
[existing local MCP server](ECOSYSTEM.md#local-mcp-server). Add a skill, package or
function wrapper only where the client needs it. The CLI remains usable on its own.

**Non-goals** include a hosted DoneWitness service, accounts, LLM judging,
per-platform forks of the core and a general plugin framework.

## Capability tiers

Grade the actual execution path. Changing the model alone does not change the tier.

| Tier | Who runs verification? |
| --- | --- |
| A — automatic | After setup and review, the agent calls DoneWitness automatically through local MCP or a local skill. |
| B — semi-automatic | The call uses remote MCP or a tunnel, or the user must confirm each run. |
| C — manual | The user pastes plan and receipt templates. There is no live verification in the client. |

A skill that only supplies text is Tier C. A client that asks before every local
call is Tier B. A pasted receipt can describe a separate CLI run, but the client
cannot establish its integrity from the pasted text.

## Core and adapter responsibilities

The adapter translates client inputs and presents results. The operator reviews
the app, command and plan, then fixes the workspace, loopback URL and application
argv at server startup. Tools accept paths within that workspace. They cannot
select a shell command. Without `--app-command`, execution is disabled. Direct
execution uses the server user's permissions. Keep credentials and raw evidence
out of prompts and templates.

The [core](ARCHITECTURE.md) freezes the plan, executes its browser procedures,
checks evidence and writes the receipt. A `FAIL` backed by evidence takes
precedence, even on an incomplete run. Otherwise uncertainty or incomplete
execution yields `UNKNOWN`. A `PASS` requires a completed run with at least
one criterion and evidence that every criterion passed.
Adapters preserve the criteria, verdict, evidence references and drift warnings.

### Public contracts

- **[Plans](PLANS.md)** use `schema_version`. Validate v1 (criteria only), v2
  (browser procedures) and v3 (adds text, value, count and hidden assertions).
  Execute only v2 and v3. Never drop assertions to fit an older version.
- **[Receipts](ARCHITECTURE.md#proofreceipt)** from this checkout use v5.
  Inspect v2–v5 against the manifest and referenced artifacts. V5 also requires
  `receipt.txt` to match the exact UTF-8 rendering of `receipt.json`. V1 lacks a
  manifest binding and cannot be inspected. Hashes detect inconsistencies but
  cannot authenticate a bundle rewritten in full. The evidence manifest and
  [CLI JSON summary](CI.md) each have their own schema v1.

The optional `donewitness-mcp` server exposes three tools over stdio. Each returns
`status` and `exit_code`. Read `structuredContent` first, with JSON text as the
fallback for older SDKs.

| MCP tool | CLI equivalent | Exit codes and result |
| --- | --- | --- |
| `validate_plan(plan, expected_digest?)` | `validate` | 0 valid format, criterion count and canonical plan digest. 2 invalid input. |
| `verify(plan, run_dir, expected_digest?)` | `verify` | 0 PASS, 1 FAIL, 2 invalid invocation or input, 3 UNKNOWN or no trustworthy result. |
| `inspect_run(run_dir)` | `inspect` | 0 intact bundle with its recorded verdict, 2 invalid input or unsupported receipt, 3 integrity warning. |

Pass the reviewed plan's digest as `expected_digest` to reject a mismatch before
startup. Use a new or empty run directory. Only `status: verified` carries a new
verdict. Distinguish a verified `UNKNOWN` from `incomplete` or `integrity_error`
(also code 3, no trusted verdict). An `input_error` returns code 2. Validation and
inspection can both succeed for an app that fails its checks.

### Adapter compatibility

Declare the target in the adapter README or beside the configuration snippet.
Give the DoneWitness release range tested, or the exact source commit for
unreleased features, plus the tools and schema versions consumed. This example
targets the checkout used for this design.

> DoneWitness commit `b4f8b8592819c5f217d68d486a8aacea2bde22fa` with `[mcp]`.
> Tools `validate_plan`, `verify`, `inspect_run`. Execute Plan v2/v3.
> Expect receipt v5 for new runs and summary v1.

The published v0.2.0 checkout predates MCP. A package version alone cannot
identify this source. Follow the [versioning policy](VERSIONING.md) when widening
support. Pre-1.0 minor releases may change behavior. Patches should preserve
documented contracts. Breaking changes require release notes and upgrade guidance.

Client paths, packaging, instructions and presentation may change independently.
For a declared target, keep tool names, argument and result meanings, schema
semantics, exit codes and verdict rules fixed. Use documented interfaces only.
Stop with a compatibility error on unsupported formats or missing required fields.
Rerun the adapter checks before claiming support for a new target.

## Platform entry points

The platform facts below were checked on 2027-01-01 unless noted. Tiers describe achievable
paths. End-to-end use in each named client remains **UNVERIFIED**. Adapter choices
and costs are design estimates. **S** covers configuration or templates, **M**
adds packaging or a local wrapper, and **L** requires a new transport boundary.

### Claude Code

[Claude Code MCP](https://code.claude.com/docs/en/mcp) accepts local stdio servers
via `.mcp.json` or `claude mcp add`. [Skills](https://claude.com/docs/connectors/building/skills)
use `SKILL.md` in `~/.claude/skills/` or `.claude/skills/`. Plugins can bundle
skills, commands, agents, hooks and MCP servers. Skills over MCP is in beta.

**Local stdio · S.** Use the [project configuration](../adapters/claude-code/.mcp.json).
The [Phase 1 check](STAGE1_MCP_TESTS.md) parsed the JSON. Claude Code was unavailable.

### Codex (OpenAI)

[Codex MCP](https://developers.openai.com/codex/mcp/) uses `[mcp_servers.*]` in
`config.toml`. The maintainer also checked this layout locally. Other entry
points in the same review were `.agents/skills/<name>/SKILL.md`, `AGENTS.md`
instructions, plugins and the marketplace.

**Local stdio · S.** Use the [TOML snippet](../adapters/codex/config.toml).
In [Phase 1](STAGE1_MCP_TESTS.md), Codex 0.180.0 listed the enabled server
and displayed the configured stdio command. Tool calls used the Python client.

### Antigravity (Google)

The app, IDE and CLI share [MCP configuration](https://developers.google.com/workspace/guides/configure-mcp-servers)
at `~/.gemini/config/mcp_config.json` or workspace `.agents/mcp_config.json`.
Entry points include local stdio, remote Streamable HTTP, plugins, skills and
the CLI's `agy mcp add`. See the [Antigravity codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity).

**Local stdio · S.** Use the [JSON snippet](../adapters/antigravity/mcp_config.json).
In [Phase 1](STAGE1_MCP_TESTS.md), CLI 1.5.18 listed and added the server
without login. Tool calls used the Python client.

### Gemini CLI

**Local extension · M.** The [Gemini CLI package](../adapters/gemini-cli/README.md)
bundles the operator-configured stdio server and `GEMINI.md` instructions in
the [extension format](https://geminicli.com/docs/extensions/reference/).
[Phase 3](STAGE3_TESTS.md) validated the manifest, installed and enabled
the extension on Gemini CLI 0.71.1, and `gemini mcp list` reported the
server Connected. In-session prompts and model calls remain **UNVERIFIED**
(stored OAuth session expired).

The [June 2026 migration account](https://dev.to/skryvo/gemini-cli-mcp-and-extensions-after-the-antigravity-move-2aa7)
(secondary) reports that free, Google AI Pro and Ultra users moved to Antigravity
CLI. Gemini CLI remains for Code Assist Standard/Enterprise licenses and paid API keys.

### WorkBuddy (Tencent)

The [WorkBuddy Code plugin API reference](https://www.tencentcloud.com/document/product/1316/84469)
describes `skills/<name>/SKILL.md`, automatic skill discovery and a root
`.mcp.json` for bundled servers. The [WorkBuddy Code Agent SDK MCP integration](https://www.tencentcloud.com/document/product/1316/84483)
(Preview, SDK v0.1.24+) supports stdio, HTTP and SSE. These references were
checked on 2027-01-02. SDK support alone establishes no client reachability.

**Tier C · M.** The [WorkBuddy package](../adapters/workbuddy/README.md)
bundles the skill and operator-configured stdio server. [Phase 4](STAGE4_TESTS.md)
verified the configuration and local protocol with the Python MCP client.
WorkBuddy local and cloud modes, including prompts, remain **UNVERIFIED**.
For the skill alone, use `~/.workbuddy/skills/` or UI upload and follow the
[manual templates](../adapters/tier-c/README.md).

A [November 2026 third-party test](https://lianjieqi.ai/articles/install-mcp-skill-in-agents/)
found that cloud-container tasks could not reach a server on the user's machine.
Check each mode independently. Tier A requires observed automatic local stdio
calls. A working call that requires confirmation each time is Tier B.

### DeepSeek

**Developer API · M.** The [Python wrapper](../adapters/deepseek/README.md)
maps [DeepSeek function calls](https://api-docs.deepseek.com/guides/tool_calls/)
to the three local MCP tools. Only the operator sets the app command.
[Phase 3 mock calls](STAGE3_TESTS.md) exercised real verification and inspection.
The live API loop is **UNVERIFIED**. Tier A requires observed automatic local calls.

**Consumer app · Tier C · S.** Use the [manual templates](../adapters/tier-c/README.md).
The [local checks](TIER_C_TEMPLATE_TESTS.md) used no consumer app. A consumer
plugin or MCP entry point is **UNVERIFIED**. API function calling establishes no app access.

### ChatGPT App

The [connector guide](https://agentsfordevs.com/guides/chatgpt-mcp-connectors)
and [custom connector guide](https://mcpeasy.net/chatgpt-custom-connector) are
secondary sources checked against OpenAI documentation and help in December 2026.
Custom MCP servers are added as plugins on the web only at `chatgpt.com/plugins`.
They require remote HTTPS (Streamable HTTP or SSE), with OpenAI's Secure MCP
Tunnel for private servers. Authentication options are OAuth or no auth.
API keys are unsupported.

The guides report admin-created full MCP access including write actions for
Business, Enterprise and Edu, and read/fetch only for Pro. Free and Plus access
was unstated in OpenAI help and remains **UNVERIFIED**.

**Tier C for most consumers · S. Tier B at best · L.** Use the
[manual templates](../adapters/tier-c/README.md). The [local checks](TIER_C_TEMPLATE_TESTS.md)
did not exercise ChatGPT App. Local stdio cannot connect directly.
A live path would require suitable plan permissions
and an HTTPS adapter or tunnel. Keep that work outside the local-only design.

## Rollout and acceptance

For each live adapter, record the client
and core versions, execution mode and any prompts. Use the same reviewed
[expense plan](../examples/expenses.plan.json) for the working app and
`fake-save`. Require PASS (0) and FAIL (1) respectively, with the same plan
digest. Inspection must return 0 for both bundles and preserve each verdict.
Check that startup failure yields UNKNOWN (3), a digest mismatch prevents
execution (2) and editing a copy of the v5 text receipt makes inspection return
3 without a trusted verdict. Claim Tier A only after observing automatic local calls.

| Phase | Deliverable | Acceptance criteria |
| --- | --- | --- |
| 1 | [Local snippets](../adapters/README.md) for Claude Code, Codex and Antigravity. [Protocol checks passed, client runs pending](STAGE1_MCP_TESTS.md). | Each client discovers all three tools and meets the live checks. Record Tier B where confirmation is required. |
| 2 | [Shared Tier C plan and receipt templates](../adapters/tier-c/README.md) for manual use, including DeepSeek's consumer app. [Local CLI checks](TIER_C_TEMPLATE_TESTS.md), clients UNVERIFIED. | A pasted draft validates locally after completion. The blank receipt claims no verdict and the instructions require separate CLI verification and inspection. |
| 3 | [Gemini CLI extension](../adapters/gemini-cli/README.md) and [DeepSeek developer wrapper](../adapters/deepseek/README.md). [Extension installed and connected; mock runs checked](STAGE3_TESTS.md). In-session and live-API paths UNVERIFIED. | Install on an eligible Gemini CLI setup and exercise the wrapper in a developer loop. Both meet the live checks without accepting model-supplied commands. |
| 4 | [WorkBuddy skill package](../adapters/workbuddy/README.md). [Local configuration and protocol checks passed](STAGE4_TESTS.md). Local and cloud client modes UNVERIFIED, Tier C. | Verify the manual workflow in each mode. Record reachability and prompts per mode. Require the live checks before raising either tier. |
| 5 | Document the ChatGPT App template workflow and assess remote feasibility. | Demonstrate manual handoff without claiming a live call. Keep Tier C unless a separate product and security review approves a transport and an eligible plan passes live checks. |

## Open questions

- Which client versions and permission settings allow a full run without prompts?
- Can WorkBuddy local mode reach local stdio? Does the cloud limitation still hold?
- Does the DeepSeek consumer app expose a plugin or MCP entry point?
- What access do ChatGPT Free and Plus provide? Can a private transport meet the
  local-only boundary without adding a hosted DoneWitness component?

## 中文摘要

DoneWitness 只维护一套本地验证核心。各平台通过配置、技能包或轻量封装调用同一组工具。
核心按冻结的计划执行检查，根据证据生成 PASS、FAIL 或 UNKNOWN 回执。模型不参与判定。
适配器须注明目标版本或源码提交、所用工具和格式版本。

Claude Code、Codex 和 Antigravity 已有本地 MCP 配置示例。[手动模板](../adapters/tier-c/README.md)
已通过[本地 CLI 检查](TIER_C_TEMPLATE_TESTS.md)，尚未在客户端中实测。
Gemini CLI 扩展和 DeepSeek API 封装已提供。[第三阶段](STAGE3_TESTS.md)已在 Gemini CLI
0.71.1 上验证、安装扩展且 MCP 连接成功，并用模拟的 DeepSeek 调用验证了本地应用。
Gemini CLI 会话内调用、DeepSeek 真实 API 调用尚未验证。通过本地 MCP 或技能自动调用才算 Tier A。
远程调用、隧道或逐次确认属于 Tier B。手动粘贴模板属于 Tier C，无法实时验证。
[WorkBuddy 技能包](../adapters/workbuddy/README.md)已通过[第四阶段](STAGE4_TESTS.md)的配置和本地 MCP
协议检查。WorkBuddy 本地和云端模式的连通性及授权提示均未实测，暂按 Tier C 处理。
DeepSeek 消费端入口尚未验证。ChatGPT App 最后评估，
多数个人用户按 Tier C 处理。各平台的实际等级以相应客户端的运行记录为准。
