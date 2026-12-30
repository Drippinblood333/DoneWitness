"""GitHub-specific presentation and gating around the installed DoneWitness CLI."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from donewitness.cli import EXIT_UNKNOWN, EXIT_USAGE, _verification_exit_code
from donewitness.domain import Verdict
from donewitness.evidence import EVIDENCE_MANIFEST_FILENAME, EvidenceError, EvidenceStore
from donewitness.inspection import RunIntegrityError, inspect_run_directory
from donewitness.receipt import RECEIPT_JSON_FILENAME, RECEIPT_TEXT_FILENAME, ReceiptCriterionResult

MARKER = "<!-- donewitness:verification -->"


def cli(directory: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    for name in (
        "GH_TOKEN",
        "GITHUB_TOKEN",
        "GITHUB_OUTPUT",
        "GITHUB_ENV",
        "GITHUB_PATH",
        "GITHUB_STEP_SUMMARY",
        "GITHUB_STATE",
    ):
        env.pop(name, None)
    return subprocess.run(
        [sys.executable, "-I", "-m", "donewitness", *args],
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def criterion_lines(criteria: tuple[ReceiptCriterionResult, ...]) -> list[str]:
    # Never interpolate arbitrary plan text, diagnostics or evidence into Markdown.
    lines = []
    # Keep comments bounded, showing non-passing checks first.
    ordered = sorted(enumerate(criteria, 1), key=lambda pair: pair[1].verdict == Verdict.PASS)
    for index, item in ordered[:20]:
        name = item.criterion_id
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", name):
            name = f"criterion-{index}"
        lines.append(f"- `{name}` — {item.verdict.value}")
    if len(ordered) > 20:
        lines.append(f"- {len(ordered) - 20} more in the receipt")
    return lines


def record(
    status: str,
    verdict: str = "",
    run: Path | None = None,
    criteria: tuple[ReceiptCriterionResult, ...] = (),
) -> None:
    lines = [f"### DoneWitness — {verdict or status}", ""]
    lines.extend(criterion_lines(criteria))
    if run:
        lines.extend(["", f"Receipt: `{run.name}/{RECEIPT_JSON_FILENAME}`"])
    report = "\n".join(lines).rstrip("\n")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        print(report, file=summary)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as outputs:
        print(f"status={status}", f"verdict={verdict}", sep="\n", file=outputs)
        print(f"report={json.dumps(report)}", file=outputs)
        if run:
            print(f"run-dir={run}", file=outputs)
            print(f"artifact-name={run.name}", file=outputs)
            print(f"receipt-path={run / RECEIPT_JSON_FILENAME}", file=outputs)


def check_bundle(run: Path, result: subprocess.CompletedProcess[str]) -> None:
    summary = json.loads(result.stdout)
    receipt = inspect_run_directory(run).receipt
    verdict = receipt.overall_verdict
    if (
        not isinstance(summary, dict)
        or summary.get("output_schema_version") != 1
        or summary.get("verdict") != verdict.value
        or summary.get("exit_code") != result.returncode
        or result.returncode != _verification_exit_code(verdict)
        or summary.get("receipt_json_path") != str(run / RECEIPT_JSON_FILENAME)
    ):
        raise RunIntegrityError("CLI result and receipt disagree")
    # upload-artifact walks the directory. Exclude unexpected files and links even
    # if they are unrelated to the receipt and therefore outside inspect's scope.
    files = {RECEIPT_JSON_FILENAME, RECEIPT_TEXT_FILENAME, EVIDENCE_MANIFEST_FILENAME}
    files.update(a.relative_path for a in EvidenceStore(run).load_manifest().artifacts)
    if run.is_symlink() or any(
        path.is_symlink() or (not path.is_dir() and path.relative_to(run).as_posix() not in files)
        for path in run.rglob("*")
    ):
        raise RunIntegrityError("Unexpected bundle entry")
    record("verified", verdict.value, run, receipt.criteria)


def verify() -> None:
    workspace = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    directory = (workspace / os.environ["DW_DIRECTORY"]).resolve()
    plan = (directory / os.environ["DW_PLAN"]).resolve()
    try:
        command = json.loads(os.environ["DW_COMMAND"])
    except json.JSONDecodeError:
        command = None
    if (
        not directory.is_relative_to(workspace)
        or not directory.is_dir()
        or not plan.is_relative_to(workspace)
        or not isinstance(command, list)
        or not command
        or not all(isinstance(arg, str) and "\0" not in arg for arg in command)
        or any(os.environ[key] not in ("true", "false") for key in ("DW_COMMENT", "DW_UPLOAD"))
    ):
        record("input_error")
        return
    validation = cli(directory, "validate", "--plan", str(plan))
    if validation.returncode:
        record("input_error" if validation.returncode == EXIT_USAGE else "incomplete")
        return
    run = Path(tempfile.mkdtemp(prefix="donewitness-", dir=os.environ["RUNNER_TEMP"])).resolve()
    result = cli(
        directory,
        "verify",
        "--plan",
        str(plan),
        "--base-url",
        os.environ["DW_BASE_URL"],
        "--run-dir",
        str(run),
        "--output-format",
        "json",
        "--app-command",
        *command,
    )
    if result.returncode == EXIT_USAGE:
        record("input_error")
    elif not result.stdout:
        integrity = result.returncode == EXIT_UNKNOWN and "integrity warning:" in result.stderr
        record("integrity_error" if integrity else "incomplete")
    else:
        try:
            check_bundle(run, result)
        except (ValueError, EvidenceError, RunIntegrityError):
            record("integrity_error")
        if "warning:" in result.stderr:
            print("::warning::Review the frozen plan digest. The plan source may have changed.")


def comment() -> None:
    repo = os.environ["GITHUB_REPOSITORY"]
    endpoint = f"repos/{repo}/issues/{os.environ['DW_PR']}/comments"
    body = MARKER + "\n" + json.loads(os.environ["DW_REPORT"])
    if url := os.environ.get("DW_ARTIFACT_URL"):
        body += f"\n\n[Download receipt bundle]({url})"
    pages = subprocess.run(
        ["gh", "api", endpoint, "--paginate", "--slurp"],
        capture_output=True,
        text=True,
        check=True,
    )
    existing = next(
        (
            item["id"]
            for page in json.loads(pages.stdout)
            for item in page
            if (item.get("user") or {}).get("login") == "github-actions[bot]"
            and (item.get("body") or "").startswith(MARKER)
        ),
        None,
    )
    method = "POST"
    if existing is not None:
        endpoint = f"repos/{repo}/issues/comments/{existing}"
        method = "PATCH"
    subprocess.run(
        ["gh", "api", endpoint, "--method", method, "--input", "-"],
        input=json.dumps({"body": body}),
        text=True,
        capture_output=True,
        check=True,
    )


def main(mode: str) -> int:
    if mode == "gate":
        status = os.environ.get("DW_STATUS")
        if status == "input_error":
            return EXIT_USAGE
        if status != "verified":
            return EXIT_UNKNOWN
        try:
            return _verification_exit_code(Verdict(os.environ.get("DW_VERDICT", "")))
        except ValueError:
            return EXIT_UNKNOWN
    if mode == "verify":
        try:
            verify()
        except (OSError, RuntimeError):
            record("incomplete")
    elif mode == "comment":
        try:
            comment()
        except (OSError, subprocess.CalledProcessError, ValueError):
            print("::warning::Could not update DoneWitness PR comment. Check token permissions.")
    else:
        raise ValueError("Unknown action step")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
