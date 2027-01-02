# DoneWitness verification

When asked to verify a local web app, use the DoneWitness MCP tools. Never
judge your own work or infer success from a builder's claim. Only the operator
sets the workspace, loopback URL and app command. Never supply or change a
command, run a shell as a fallback, or put credentials or raw evidence in chat.

1. Freeze the acceptance criteria first. Obtain the operator-reviewed plan
   path and canonical digest. Stop if either is missing. Never weaken the
   plan, tests or assertions to make a run pass.
2. Call `validate_plan` with `plan` and that digest as `expected_digest`.
   Require `valid`, a matching digest and an executable Plan v2 or v3.
3. Call `verify` with the same `plan`, `expected_digest` and a fresh workspace
   `run_dir`. Only `status: verified` supplies a new verdict.
4. Call `inspect_run` on that directory for every verified verdict. Require
   `inspected`, integrity `OK`, and the same plan digest and verdict.
   Inspection exit 0 means the bundle is intact, even for FAIL or UNKNOWN.
   Report the criterion results, receipt references and any drift warning.

PASS (0) requires a completed run with evidence that every criterion passed.
An evidence-backed FAIL (1) takes precedence even on an incomplete run. Fix the
app and rerun the same frozen plan in a fresh directory. UNKNOWN (3) means
investigate the uncertainty and rerun. Never count it as a pass.

Stop on `input_error` (2), `incomplete` or `integrity_error` (3), missing
fields, mismatches or unavailable tools. Report the problem without claiming
a trusted verdict. Never replace a reviewed digest with a newly observed one.
