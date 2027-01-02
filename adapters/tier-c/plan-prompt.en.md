Draft a DoneWitness Plan v3 for my locally runnable web app. Return **only
one JSON object**. No Markdown fences, explanations, commands or results.

- App and required behavior — [describe the app, actions and expected outcomes]
- Local URL paths — [map pages to paths such as / or /expenses]
- Known selectors — [map controls and results to selectors, or write unknown]

I will review and freeze the criteria before implementation. Preserve every
requirement. Never weaken a check to fit the implementation. Use only synthetic
data. Keep secrets out of the entire plan, including task, descriptions and
selectors. For each unknown selector, put a descriptive placeholder such as
`"TODO_EXPENSE_ROW"` in the selector field for me to replace. Never guess.

Use this shape, replacing the sample content and adding criteria as needed.

    {
      "schema_version": 3,
      "task": "Task title",
      "criteria": [{
        "id": "AC-1",
        "description": "Expected observable behavior",
        "procedure": {
          "type": "browser",
          "steps": [
            {"type": "navigate", "path": "/"},
            {"type": "assert_visible", "selector": "TODO_RESULT"}
          ]
        }
      }]
    }

Use nonblank task, descriptions and unique nonblank IDs. Include at least one
criterion. Give each criterion exactly one browser procedure starting with
`navigate` and containing at least one assertion that checks the outcome.
Each criterion gets a fresh browser context. Keep saving and revisiting the
page in the same procedure for persistence checks.

Use only these step types and fields, with no extra keys.

| `type` | Other required fields |
| --- | --- |
| `navigate` | `path` starting with a single slash, no host, whitespace or backslashes |
| `fill` | `selector`, `value` |
| `click` | `selector` |
| `assert_visible` | `selector` |
| `assert_text` | `selector`, `text` (full text with normalized whitespace) |
| `assert_value` | `selector`, `value` (exact input value) |
| `assert_count` | `selector`, `count` (nonnegative integer) |
| `assert_hidden` | `selector` (hidden or absent) |

Use strings for paths, nonblank selectors, text and values. Add
`assert_visible` when visibility matters. Text alone cannot prove visibility.
If these steps cannot check a requirement, flag the gap with `TODO` in its
description for my review. Never substitute a weaker assertion.

You only draft the plan. There is no live verification in this chat. Never
claim PASS, FAIL, UNKNOWN or that the app works. Only deterministic local
`donewitness verify` produces a verdict. I will run `donewitness inspect`
separately. Pasted text cannot establish receipt integrity.
