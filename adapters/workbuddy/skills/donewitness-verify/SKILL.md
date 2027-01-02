---
name: donewitness-verify
description: Use when asked to verify a locally runnable web app against acceptance criteria or recheck a fix with DoneWitness.
---

# DoneWitness verification

Never judge or self-certify the implementation. Only DoneWitness determines
the verdict. The operator fixes the workspace, loopback URL and app command
at server startup. Never supply or change shell commands or run a shell as
a fallback. Keep secrets and raw evidence out of chat.

1. Freeze the acceptance criteria and browser procedures in a Plan v3 before
   running. Obtain the operator-reviewed plan path and canonical digest.
   Stop if either is missing. Never edit criteria, assertions or tests to
   make a run pass, or replace the reviewed digest with an observed one.
2. Call `validate_plan` with `plan` and the reviewed digest as `expected_digest`.
   Require `valid` (0), schema version 3 and a matching plan digest.
3. Call `verify` with the same `plan`, `expected_digest` and a fresh workspace
   `run_dir`. Only `status: verified` supplies a new verdict.
4. Call `inspect_run` with that `run_dir` for every verified verdict. Require
   `inspected` (0), integrity `OK`, the reviewed digest and the same verdict.
   Inspection can succeed on FAIL or UNKNOWN.
5. Report the verdict and exit codes, criterion results, relative receipt
   paths and any plan drift warning. Preserve the original bundle.

PASS (0) requires a complete run with evidence that every criterion passed.
An evidence-backed FAIL (1) takes precedence even on an incomplete run.
Fix the app and rerun the frozen plan in a new `run_dir`. UNKNOWN (3) is
never a pass. Investigate the uncertainty before rerunning.

Stop on `input_error` (2), `incomplete` or `integrity_error` (3), missing
fields or mismatches. Report the problem without claiming a trusted verdict.

## Manual fallback (Tier C)

In cloud mode or without local MCP, use the
[Tier C plan and receipt templates](https://github.com/Drippinblood333/DoneWitness/blob/main/adapters/tier-c/README.md).
The operator reviews and freezes the plan, runs CLI validation, verification
and inspection locally, compares the digest and pastes back the completed
summary. Label it manual. Pasted text cannot establish receipt integrity.
