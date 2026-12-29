"""Offline contract, CLI and GitHub reporting checks for the composite action."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from test_distribution_scripts import _load_script
from test_e2e import PASS_PLAN, REPOSITORY_ROOT, SAMPLE_APP, unused_tcp_port

from donewitness.inspection import inspect_run_directory

ACTION = REPOSITORY_ROOT / "scripts/github_action.py"


def test_action_metadata_and_order() -> None:
    yaml = pytest.importorskip("yaml")
    action = yaml.safe_load((REPOSITORY_ROOT / "action.yml").read_text(encoding="utf-8"))
    assert action["runs"]["using"] == "composite"
    assert {
        "plan",
        "working-directory",
        "app-command",
        "base-url",
        "python-version",
        "comment",
        "upload-artifact",
    } <= action["inputs"].keys()
    for optional in ("comment", "upload-artifact"):
        assert action["inputs"][optional]["default"] == "false"
    for output in ("verdict", "receipt-path", "run-dir"):
        assert action["outputs"][output]["value"] == "${{ steps.verify.outputs." + output + " }}"
    setup, install, verify, upload, comment, gate = action["runs"]["steps"]
    assert setup["uses"].startswith("actions/setup-python@")
    assert 'pip install "$GITHUB_ACTION_PATH"' in install["run"]
    assert "playwright install" in install["run"] and "chromium" in install["run"]
    assert verify["id"] == "verify" and verify["run"].endswith(" verify")
    assert "GH_TOKEN" not in verify["env"]
    assert upload["uses"].startswith("actions/upload-artifact@")
    assert "inputs.upload-artifact" in upload["if"]
    assert comment["run"].endswith(" comment") and "inputs.comment" in comment["if"]
    assert gate["run"].endswith(" gate") and gate["if"] == "always()"


@pytest.mark.parametrize(
    ("status", "verdict", "code"),
    [
        ("verified", "PASS", 0),
        ("verified", "FAIL", 1),
        ("verified", "UNKNOWN", 3),
        ("input_error", "", 2),
        ("integrity_error", "PASS", 3),
        ("incomplete", "", 3),
        ("verified", "unexpected", 3),
        ("", "", 3),
    ],
)
def test_gate(status: str, verdict: str, code: int, monkeypatch: pytest.MonkeyPatch) -> None:
    action = _load_script(ACTION.name)
    monkeypatch.setenv("DW_STATUS", status)
    monkeypatch.setenv("DW_VERDICT", verdict)
    assert action.main("gate") == code


@pytest.mark.parametrize("verdict", ["PASS", "FAIL", "UNKNOWN", "input_error"])
def test_local_action_writes_summary_before_gate(tmp_path: Path, verdict: str) -> None:
    directory = tmp_path / "app folder"
    directory.mkdir()
    shutil.copy(SAMPLE_APP, directory / "app.py")
    port = str(unused_tcp_port())
    command = [sys.executable, "app.py", "--port", port]
    data = json.loads(PASS_PLAN.read_text(encoding="utf-8"))
    data["criteria"][0]["description"] = "Do not publish this description"
    if verdict == "FAIL":
        data["criteria"][0]["procedure"]["steps"][1]["value"] = "Bob"
    elif verdict == "UNKNOWN":
        command = [sys.executable, "-c", "raise SystemExit(1)"]
    elif verdict == "input_error":
        data["criteria"] = []
    (directory / "plan.json").write_text(json.dumps(data), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(ACTION), "verify"],
        env={
            **os.environ,
            "GITHUB_WORKSPACE": str(tmp_path),
            "GITHUB_OUTPUT": str(tmp_path / "outputs"),
            "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"),
            "RUNNER_TEMP": str(tmp_path),
            "DW_DIRECTORY": directory.name,
            "DW_PLAN": "plan.json",
            "DW_BASE_URL": f"http://127.0.0.1:{port}",
            "DW_COMMAND": json.dumps(command),
            "DW_UPLOAD": "true",
            "DW_COMMENT": "true",
        },
        text=True,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    summary = (tmp_path / "summary").read_text(encoding="utf-8")
    output = dict(
        row.split("=", 1) for row in (tmp_path / "outputs").read_text(encoding="utf-8").splitlines()
    )
    assert json.loads(output["report"]) == summary.rstrip("\n")
    assert verdict in summary and "Do not publish" not in summary
    if verdict == "input_error":
        assert output["status"] == verdict and not output["verdict"]
        assert "run-dir" not in output and "receipt-path" not in output
    else:
        assert output["status"] == "verified" and output["verdict"] == verdict
        run = Path(output["run-dir"])
        assert Path(output["receipt-path"]) == run / "receipt.json"
        assert inspect_run_directory(run).receipt.overall_verdict.value == verdict
        assert "AC-001" in summary and "receipt.json" in summary


def test_comment_creates_then_updates_only_own_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    action = _load_script(ACTION.name)
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    monkeypatch.setenv("DW_PR", "12")
    monkeypatch.setenv("DW_ARTIFACT_URL", "https://example.invalid/bundle")
    pages = [
        [
            {"user": {"login": "developer"}, "body": action.MARKER, "id": 1},
            {"user": {"login": "github-actions[bot]"}, "body": "another check", "id": 2},
        ]
    ]
    for method, verdict, endpoint in (
        ("POST", "FAIL", "repos/owner/repo/issues/12/comments"),
        ("PATCH", "PASS", "repos/owner/repo/issues/comments/42"),
    ):
        monkeypatch.setenv("DW_REPORT", json.dumps(verdict))
        with patch.object(action.subprocess, "run") as run:
            run.return_value.stdout = json.dumps(pages)
            assert action.main("comment") == 0
            listing, update = run.call_args_list
            assert "--paginate" in listing.args[0]
            assert update.args[0] == ["gh", "api", endpoint, "--method", method, "--input", "-"]
            body = json.loads(update.kwargs["input"])["body"]
            assert body.startswith("<!-- donewitness:verification -->\n" + verdict)
            assert "https://example.invalid/bundle" in body
            pages.append([{"user": {"login": "github-actions[bot]"}, "body": body, "id": 42}])
    with patch.object(action.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "gh")):
        assert action.main("comment") == 0
