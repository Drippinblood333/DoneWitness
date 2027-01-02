# Worked example — expense app with `--fault fake-save`

Filled from the [local run on 2027-01-02](../../../docs/TIER_C_TEMPLATE_TESTS.md)
using the [English form](../receipt-pasteback.en.md). Paths refer to that
machine at run time. The evidence bundle is excluded from this pack.

```text
Verdict: FAIL
Verify exit code: 1
Plan digest: sha256:ad6e61386d0df9b576b0927e8acfbbf589f3acad70c65ff3a8030f8f57548c3a
Criterion (ID | verdict | reason | evidence reference): AC-PERSISTENCE | FAIL | assert_count failed at step 7 for selector '#expenses li' | artifacts/000001-browser-observation.json
Run directory: .donewitness/tier-c-fake-save
Inspect integrity: OK
Inspect exit code: 0
Limitations and warnings:
- Local application execution is not sandboxed and uses the current user's permissions.
- Textual redaction is best-effort; rich browser artifacts may contain sensitive data.
- The Git worktree was dirty, so the recorded HEAD revision does not uniquely identify the verified source bytes.
```

**To the AI** — There is no live verification here. Pasted text cannot
establish its own integrity. Never infer a missing verdict, dispute the
receipt or re-judge the app. Help me fix a FAIL or investigate an UNKNOWN
without changing the frozen checks. After a fix I will rerun verification and
inspection locally in a fresh run directory and paste a new summary.
