# DoneWitness manual receipt summary

This blank form claims no verdict. Run `donewitness verify` locally, record
its exit code, then run `donewitness inspect` on that same bundle. Fill the
fields below from those outputs and `receipt.txt` only. Copy PASS, FAIL or
UNKNOWN exactly as recorded. Leave the verdict blank if verification produced
no trusted result, inspection failed or the reviewed plan digest differs.
Record the problem under limitations. Repeat the criterion line for each ID.
Use relative paths and omit secrets and raw evidence.

```text
Verdict:
Verify exit code:
Plan digest:
Criterion (ID | verdict | reason | evidence reference):
Run directory:
Inspect integrity:
Inspect exit code:
Limitations and warnings:
```

**To the AI** — There is no live verification here. Pasted text cannot
establish its own integrity. Never infer a missing verdict, dispute the
receipt or re-judge the app. Help me fix a FAIL or investigate an UNKNOWN
without changing the frozen checks. After a fix I will rerun verification and
inspection locally in a fresh run directory and paste a new summary.
