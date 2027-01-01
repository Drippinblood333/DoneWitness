# DoneWitness

[English](../README.md) · [v0.2.0 发布说明](https://github.com/Drippinblood333/DoneWitness/releases/tag/v0.2.0) · [PyPI](https://pypi.org/project/donewitness/)

DoneWitness 是一款命令行工具，在 Chromium 中按你审阅过的验收计划检查 AI 编写的本地 Web 应用，
并生成回执，列出每项检查的 **PASS**、**FAIL** 或 **UNKNOWN** 结论。PASS 和 FAIL 必须有证据支持。

![DoneWitness 检查记账应用。页面显示“Saved”，输入校验和金额计算均通过，但重新打开页面后记录消失，持久化检查失败。](assets/demo.gif)

## 开始使用

在 [v0.2.0 仓库根目录](#获取示例)下激活 Python 3.12–3.14 虚拟环境，用 Bash 运行以下命令。

```bash
python -m pip install donewitness==0.2.0 && python -m playwright install --only-shell chromium
donewitness verify --plan examples/expenses.plan.json \
  --base-url http://127.0.0.1:8765 --run-dir .donewitness/fake-save \
  --app-command python examples/expenses_app.py --fault fake-save
```

**预期结果为 `FAIL`（退出码 1）。** 页面显示“Saved”，但重新加载后记录消失了。
打开 `.donewitness/fake-save/receipt.txt` 即可查看哪项检查失败。
运行时不需要大模型、账号或云服务。

### 获取示例

如果还没有本地仓库，先下载与安装版本匹配的示例，再从仓库根目录运行上面的命令。

```console
git clone --depth 1 --branch v0.2.0 https://github.com/Drippinblood333/DoneWitness.git
cd DoneWitness
```

### 查看回执

```bash
grep -E "AC-|assert_count" .donewitness/fake-save/receipt.txt
donewitness inspect --run-dir .donewitness/fake-save
```

`AC-PERSISTENCE` 在第 7 步失败，重新加载页面后的记录数与预期不符。
`Integrity: OK` 表示证据完整性检查通过，应用的验收结果仍是 `FAIL`。

检查安装版本，离线校验计划格式，再用同一份计划验证正常应用。三项检查都应通过。

```bash
donewitness --version
donewitness validate --plan examples/expenses.plan.json
donewitness verify --plan examples/expenses.plan.json \
  --base-url http://127.0.0.1:8765 --run-dir .donewitness/expenses \
  --app-command python examples/expenses_app.py
donewitness inspect --run-dir .donewitness/expenses
```

要试验金额计算错误，可改用 `--fault wrong-total`。每次执行可使用新目录或已有的空目录。
`--app-command` 必须是最后一个 DoneWitness 参数，之后的内容全部属于应用启动命令。
Linux 可能需要额外安装 Chromium 系统依赖，参见 [CLI 指南](CLI_REFERENCE.md)。

## 页面说“保存成功”，真的保存了吗？

项目自带一个小型记账示例。同一份验收计划，对三种实现得到不同结果：

| 实现 | 输入校验 | 金额与表单状态 | 返回页面后数据仍在 |
| --- | --- | --- | --- |
| 正常应用 | PASS | PASS | PASS |
| 金额算错 | PASS | **FAIL** | PASS |
| 假保存 | PASS | PASS | **FAIL** |

这是实际浏览器执行的受控故障演示。示例使用 localStorage，证明的是这些检查能发现
相应故障，不代表验证了生产数据库，也不代表能够发现所有问题。

[待办应用验证记录](REAL_USE_EVIDENCE.md)包含开发前冻结的验收计划、两次运行的回执摘录和单独的服务重启检查。

## v0.2.0 的改进

- 新增文本、输入值、元素数量和隐藏状态四类断言，使用显式 Plan v3。
- 离线 `validate` 检查计划格式并计算摘要，格式有效不等于应用验收通过。
- 延迟加载执行依赖。本机帮助/版本查询启动中位耗时分别约为 **416→130 ms**、
  **420→120 ms**；仅指 CLI 启动，不代表浏览器验证整体提速。
- 应用启动阶段被中断时，仍保存不完整的 UNKNOWN 回执。
- 保持既有 Plan v1/v2 契约和摘要，不增加运行依赖。

性能数据来自 Windows/Python 3.14.3，同环境交替执行，每条命令每个版本测量 15 次。
[原始数据与验证记录](releases/v0.2.0-evidence.md)公开了测量方式与限制。

## 用到自己的项目

先审阅验收标准，再修改 [示例计划](../examples/expenses.plan.json)中的操作和断言。
依次执行 `validate`、`verify`、`inspect`，查看每项结果及其证据。

当前源码的新运行生成 v5 回执。`inspect` 会逐字节核对 `receipt.txt` 与 JSON 回执的 UTF-8
渲染。历史 v2–v4 归档只需 JSON 回执、证据清单和引用的证据文件即可通过完整性检查。

计划格式有效时，`validate` 返回 0，输入无效时返回 2。
证据包完整时，即使原判定为 FAIL 或 UNKNOWN，`inspect` 也返回 0。
输入无效时，`inspect` 返回 2，完整性检查失败时返回 3。

| `verify` 退出码 | 含义 |
| --- | --- |
| 0 | PASS：声明的检查全部通过 |
| 1 | FAIL：至少一项检查有证据表明失败，即使运行未完整结束 |
| 2 | 参数或计划无效 |
| 3 | UNKNOWN 或无法得出可信结果 |

PASS 只覆盖你写下的检查，遗漏需求不会自动补全。默认直接执行模式使用你的用户权限；
可选 Docker 模式也不构成恶意代码安全保证。截图和 trace 属于可选库级捕获，默认不会开启。
证据摘要用于发现不一致，不是防伪签名。

## 生态入口

在包含这两个入口的源码目录运行 `python -m pip install ".[mcp]"`，即可安装可选的 stdio 服务。
参见 [Claude Code 和 Codex 配置](ECOSYSTEM.md#local-mcp-server)及
[GitHub Action 最小工作流](ECOSYSTEM.md#composite-github-action)。
只执行审阅过的计划和应用。工作区路径限制无法隔离应用进程。
检出代码需要 `contents: read`，仅在启用 PR 评论时增加 `pull-requests: write`。
fork 的只读令牌可能导致评论失败，验收结论仍会保留。证据上传默认关闭。

### 平台适配

[平台适配等级](MULTIPLATFORM.md)取决于智能体调用 DoneWitness 的方式。
Tier A 可通过本地 MCP 或技能自动调用，例如 Claude Code 和 Codex。
Tier B 通过远程 MCP 或隧道调用，或由用户逐次确认执行。
Tier C 由用户手动粘贴计划和回执模板，不提供实时验证。

[计划格式](PLANS.md) · [完整 CLI](CLI_REFERENCE.md) · [安全与隐私](SECURITY_AND_PRIVACY.md) · [贡献指南](../CONTRIBUTING.md)

欢迎通过 [Issues](https://github.com/Drippinblood333/DoneWitness/issues) 分享可复现的问题，
尤其是漏掉的故障或难以理解的 UNKNOWN。请去除敏感信息；漏洞使用[私密报告渠道](../SECURITY.md)。
