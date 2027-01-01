# Verifying a local todo app built from a frozen spec

**2027-01-01 (Beijing, UTC+8)** · DoneWitness 0.2.0 · Linux · Python 3.12.3

The first attempt returned **UNKNOWN** because Chromium could not launch.
The first run that executed the browser procedures **passed all six**.
No application defect surfaced. The app and plan stayed unchanged between runs.

## What was agreed before coding

The request was to build a small todo list with HTML forms and JSON persistence.
Users should be able to add, list, complete and delete todos. Blank titles should
be rejected and changes should survive navigation, reload and server restart.

1. At 12:15 Beijing time, commit `41dad6c` froze the [spec](../examples/real-use-todo/SPEC.md)
   and [Plan v3 procedures](../examples/real-use-todo/todo.plan.json) on top of `284424a`.
2. At 12:16, commit `8fee225` added only [app.py](../examples/real-use-todo/app.py).
   The same AI agent switched roles and built from the spec without reopening the plan.
   The single-file Python server uses only the standard library. It renders HTML,
   handles POST forms and replaces a JSON file on each successful change.
3. DoneWitness ran the frozen procedures against the committed app on loopback.
   The verdict came from browser assertions and evidence checks. One agent wrote
   both the plan and the app, so they could share the same blind spots.

Each run started with a missing data file. Browser contexts were fresh per
criterion, while the server and file were shared. The two rejection checks ran
first, submitting an empty string and three spaces respectively. Each required
a visible “Title is required” error on submission. The list had to contain zero
rows immediately and after a fresh GET of `/`. The remaining checks used distinct
titles. For reload checks the plan navigated to `/` again.

## Receipts and exit codes

Before each attempt, `validate` exited 0 with Plan v3, six criteria and the
same canonical digest. Both v5 receipts recorded these fields.

```text
Plan: sha256:61d0d149001a5d256c93a362e21fde9a1256d1f28d594d652f350f8883d591f4
Source revision: 8fee225c2a0a9c5fa27a879853beb8b3be15c127
Dirty worktree: no
```

| Attempt | Playwright | Completed | Verdict | `verify` exit | `inspect` exit | Inspection |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1.65.2 | No | UNKNOWN | 3 | 0 | Integrity: OK |
| 2 | 1.66.1 | Yes | PASS | 0 | 0 | Integrity: OK |

### Attempt 1

The process log showed the app listening on port 8765. Playwright expected
Chromium revision 1255, which was missing from the local cache. All six browser
observations reported the same launch error. Selected lines from `receipt.txt` follow.

```text
Verdict: UNKNOWN
Run completed: no
Evidence manifest: sha256:4d189eed594dae192ccfac3ca9fcc2f0fe5a3105638456ad0950a39877d93a2e
UNKNOWN AC-EMPTY  An empty title shows an error and leaves the list empty after reload
        Reason: Chromium could not launch
UNKNOWN AC-SPACES  A whitespace-only title shows an error and leaves the list empty after reload
UNKNOWN AC-ADD  Adding a todo shows its title and open status and clears the input
UNKNOWN AC-RETURN  A new todo survives a visit to the About page and back
UNKNOWN AC-DONE  An open todo marked done still reads Done after reload
UNKNOWN AC-DELETE  Deleting one todo removes it after reload and leaves another visible
```

### Attempt 2

A new virtual environment used Playwright 1.66.1 with cached revision 1260
(Chrome for Testing 161.0.8219.4, launched headlessly). The installed headless
shell path linked to that Chrome executable. Selected lines from `receipt.txt` follow.

```text
Verdict: PASS
Run completed: yes
Evidence manifest: sha256:2f35dfaa55ab43fac6b561c2b408bdfb86d7d584f74eb839e397695bd890aaff
PASS    AC-EMPTY  An empty title shows an error and leaves the list empty after reload
PASS    AC-SPACES  A whitespace-only title shows an error and leaves the list empty after reload
PASS    AC-ADD  Adding a todo shows its title and open status and clears the input
PASS    AC-RETURN  A new todo survives a visit to the About page and back
PASS    AC-DONE  An open todo marked done still reads Done after reload
PASS    AC-DELETE  Deleting one todo removes it after reload and leaves another visible
```

Each bundle contained six browser observations and one process log.
`inspect` checked the receipts, manifest and referenced evidence. Its success
on the incomplete run illustrates that bundle integrity alone cannot establish
application behavior. These are excerpts. The generated bundles stay local.

## Reproduce the browser run

Use Bash in the repository root at `8fee225` or a checkout containing this
example. Later commits will report a different source revision. Use a free
loopback port. The setup below installs a matching managed browser on a fresh
machine. The recorded run used the local cache described above.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]" playwright==1.66.1
python -m playwright install chromium
python -c 'import donewitness; print(donewitness.__file__)'

export PORT=8765
example=examples/real-use-todo
python -m donewitness validate --plan "$example/todo.plan.json"
echo "validate exit $?"
mkdir -p .donewitness
work=$(mktemp -d .donewitness/todo.XXXXXX)
echo "$work"
python -m donewitness verify --plan "$example/todo.plan.json" \
  --base-url "http://127.0.0.1:$PORT" --run-dir "$work/run" \
  --app-command python "$example/app.py" --data-file "$work/todos.json"
echo "verify exit $?"
python -m donewitness inspect --run-dir "$work/run"
echo "inspect exit $?"
cat "$work/run/receipt.txt"
```

Check that the printed import path is under this checkout's `src/`. Attempt 1
used the same CLI commands with `../repo/.venv/bin` first on `PATH` and
`PYTHONPATH="$PWD/src"`. Attempt 2 used this checkout's editable install.
Use a new `work` directory for every attempt to keep prior evidence and start
with an empty list. Manifest digests vary with capture times.

## Separate restart check

Plan v3 cannot restart the server. After DoneWitness stopped the app, a
separate check compared the saved JSON with the expected rows, launched a new
process with that file and checked the HTML returned by `GET /`. Both contained
exactly the four rows below. No blank title or deleted “Pick up parcel” remained.

```text
[('Buy milk', 'Open'), ('Call Sam', 'Open'), ('Pay rent', 'Done'), ('Water basil', 'Open')]
```

Run this in the same shell after a passing verification. The JSON and restart
result are outside the receipt and its integrity checks.

```bash
python - "$example/app.py" "$work/todos.json" <<'PY'
import json, re, subprocess, sys
from pathlib import Path
from urllib.request import urlopen

app, data = sys.argv[1:]
expected = [("Buy milk", "Open"), ("Call Sam", "Open"),
            ("Pay rent", "Done"), ("Water basil", "Open")]
rows = json.loads(Path(data).read_text()).values()
assert [(r["title"], "Done" if r["done"] else "Open") for r in rows] == expected
server = subprocess.Popen([sys.executable, app, "--data-file", data],
                          stdout=subprocess.PIPE, text=True)
try:
    url = server.stdout.readline().strip().split()[-1]
    with urlopen(url + "/", timeout=5) as response:
        html = response.read().decode()
    pairs = re.findall(r'<span class="title">([^<]*)</span>\s*<span class="status">([^<]*)</span>', html)
    assert html.count("<li>") == len(expected) and pairs == expected
    print(pairs)
finally:
    server.terminate()
    server.wait(timeout=5)
PY
```

This exercise covers one small local app, one browser configuration that ran
the checks and a normal process restart. It does not establish crash durability,
multi-user correctness, security or a defect detection rate.
