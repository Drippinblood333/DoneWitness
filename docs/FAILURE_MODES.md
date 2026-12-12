# Failure modes

In a finalized run, any criterion with `FAIL` takes precedence over `UNKNOWN` and
incomplete execution. Check the selector before diagnosing an application defect.
Plan v2 can report a malformed, nonblank `assert_visible` selector as `FAIL`, while v3
reports `UNKNOWN`. Both versions reject blank selectors during validation.

| Condition | Classification | Receipt normally exists | Verdict | Exit | Reviewer action |
| --- | --- | --- | --- | ---: | --- |
| Invalid Plan | invalid input | no | none | 2 | fix schema/content before retrying |
| Plan v1 execution request | unsupported executable input | no | none | 2 | supply executable Plan v2 or v3 |
| Nonempty or unwritable run directory | invalid destination | no new receipt | none | 2 | choose a new or empty writable directory |
| Stale/pre-existing endpoint | attribution preflight failure | no | none | 2 | select a closed loopback port |
| App start failure | operational | yes | `UNKNOWN` | 3 | check the command and any available process log |
| Readiness timeout | operational | yes | `UNKNOWN` | 3 | inspect logs, endpoint, and timeout |
| Browser infrastructure error | operational | yes | `UNKNOWN`, or `FAIL` from another criterion | 3 or 1 | repair Chromium/runtime and retry |
| Deterministic assertion contradiction | verification result | yes | `FAIL` | 1 | fix the application or acceptance criteria through review |
| Application early exit | operational | yes | `UNKNOWN`, or an established `FAIL` | 3 or 1 | inspect process log and lifecycle |
| Browser observation capture failure | insufficient evidence | yes if finalizable | affected criterion `UNKNOWN`, any other `FAIL` dominates | 3 or 1 | check evidence limits and storage |
| Bundle finalization or final integrity failure | integrity/operational uncertainty | no trusted result; files may exist | none trusted | 3 | preserve for diagnosis; do not consume as a normal result |
| Cleanup failure | incomplete lifecycle | yes when finalizable | `UNKNOWN`, or existing `FAIL` remains dominant | 3 or 1 | inspect exact managed resources before cleanup |
| Plan drift warning | post-snapshot warning | yes | frozen verdict unchanged | 0, 1, or 3 | compare frozen digest with current plan |
| Docker preflight failure | invalid/unsupported configuration | no | none | 2 | fix daemon, image, URL, source, or limits |
| Docker runtime failure | operational | yes when finalizable | `UNKNOWN`, or an established `FAIL` | 3 or 1 | inspect Docker diagnostics and managed resources |
| Docker startup interrupted | incomplete execution | yes when finalizable | `UNKNOWN` | 3 | check receipt limitations for unconfirmed cleanup and inspect the run's container and network |
| Revision resolution failure | invalid local revision input | no | none | 2 | use an existing local commit selector |
| Gitlink/submodule rejection | unsupported source input | no | none | 2 | remove gitlinks or verify a supported tree |
| Disposable worktree setup failure | operational | no | none | 3 | check Git diagnostics and worktree registrations |
| Disposable worktree source dirty | source-integrity uncertainty | yes | `UNKNOWN`, or `FAIL` remains dominant | 3 or 1 | review source mutation evidence |
| Worktree source state unknown | source-integrity uncertainty | yes | `UNKNOWN`, or `FAIL` remains dominant | 3 or 1 | inspect repository/worktree manually |
| Worktree cleanup uncertainty | cleanup uncertainty | yes when finalizable | `UNKNOWN`, or `FAIL` remains dominant | 3 or 1 | inspect `git worktree list`; avoid global prune |
| Interrupt during startup, readiness, or browser execution | incomplete execution | yes if finalizable | `UNKNOWN` | 3 | inspect bundle and confirm cleanup |
| Inspect input error | invalid inspection input | existing target is not accepted | none | 2 | provide a run directory with a valid v2–v5 JSON receipt |
| Inspect integrity mismatch | integrity uncertainty | existing receipt exists but is untrusted | recorded verdict preserved | 3 | compare the JSON receipt, manifest, artifacts, and v5 text receipt |

Exit `3` is never a pass. A finalized reviewable `UNKNOWN` may provide machine JSON, while a failure
that prevents trusted finalization or final self-inspection provides diagnostics only.
