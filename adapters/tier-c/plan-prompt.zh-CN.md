请为我能在本地运行的 Web 应用起草 DoneWitness Plan v3。**只输出一个 JSON 对象**，
不要添加 Markdown 代码围栏、解释、命令或结果。

- 应用和验收要求 — [描述应用、操作和预期结果]
- 本地 URL 路径 — [列出各页面的路径，例如 / 或 /expenses]
- 已知选择器 — [列出控件和结果对应的选择器，不清楚的写“未知”]

我会在实现前审阅并冻结验收标准。请保留每项要求，不得为了适应实现而降低标准。
只用虚构的测试数据。整个计划都不得包含密钥、密码等敏感信息，尤其是任务名称、
描述和选择器。遇到未知选择器，在 `selector` 字段中填写 `"TODO_EXPENSE_ROW"`
这类能说明用途的占位符，留给我补全，绝不能猜测。

按以下结构替换示例内容，按需增加验收项。

    {
      "schema_version": 3,
      "task": "任务名称",
      "criteria": [{
        "id": "AC-1",
        "description": "可观察的预期行为",
        "procedure": {
          "type": "browser",
          "steps": [
            {"type": "navigate", "path": "/"},
            {"type": "assert_visible", "selector": "TODO_RESULT"}
          ]
        }
      }]
    }

任务名称、描述和 ID 均不能为空，ID 必须唯一。至少列出一项验收标准。
每项只能有一个浏览器验证流程，第一步必须是 `navigate`，且至少有一个断言检查预期结果。
每项都使用新的浏览器上下文。检查持久化时，保存和重新访问页面必须在同一流程内完成。

只允许使用下列步骤类型及其字段，不要增加其他字段。

| `type` | 其他必填字段 |
| --- | --- |
| `navigate` | `path`（以单个斜杠开头，不含主机名、空白字符或反斜杠） |
| `fill` | `selector`、`value` |
| `click` | `selector` |
| `assert_visible` | `selector` |
| `assert_text` | `selector`、`text`（规范化空白后匹配完整文本） |
| `assert_value` | `selector`、`value`（精确匹配输入框的值） |
| `assert_count` | `selector`、`count`（非负整数） |
| `assert_hidden` | `selector`（隐藏或不存在） |

路径、选择器、文本和值都用字符串，选择器不能为空。需要检查可见性时加上
`assert_visible`，仅匹配文本无法证明元素可见。
如果这些步骤无法验证某项要求，请在该项描述中用 `TODO` 标出缺口，留给我审阅。
不得改用更宽松的断言。

你只负责起草计划。当前对话没有实时验证，不能声称 PASS、FAIL、UNKNOWN 或应用已正常工作。
只有在本地执行确定性的 `donewitness verify` 才能得出判定。我会另行运行
`donewitness inspect` 检查回执完整性。粘贴的文字本身无法证明回执完整。
