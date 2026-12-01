"""Read-only run-directory integrity inspection and CLI behavior tests."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

import pytest
from pytest import CaptureFixture

from donewitness.cli import EXIT_SUCCESS, EXIT_UNKNOWN, EXIT_USAGE, main
from donewitness.domain import (
    AcceptanceCriterion,
    Verdict,
    VerificationPlan,
    VerificationResult,
)
from donewitness.evidence import EvidenceKind, EvidenceStore
from donewitness.inspection import inspect_run_directory, sha256_file
from donewitness.provenance import SourceProvenance
from donewitness.receipt import (
    EnvironmentMetadataV2,
    ProofReceiptV2,
    ProofReceiptV3,
    ProofReceiptV4,
    ProofReceiptV5,
    build_receipt_v2,
    load_receipt,
    render_receipt_json,
    render_receipt_text,
)


def make_run(run_dir: Path) -> Path:
    return make_authority_run(
        run_dir,
        verdict=Verdict.PASS,
        referenced_kind=EvidenceKind.BROWSER_OBSERVATION,
        referenced_criterion_id="AC-001",
    )


def make_authority_run(
    run_dir: Path,
    *,
    verdict: Verdict,
    referenced_kind: EvidenceKind,
    referenced_criterion_id: str | None,
    include_unreferenced_observation: bool = False,
) -> Path:
    store = EvidenceStore(run_dir)
    if include_unreferenced_observation:
        store.record_json(
            kind=EvidenceKind.BROWSER_OBSERVATION,
            payload={"criterion_id": "AC-001", "reason": "visible", "verdict": "PASS"},
            producer="test",
            criterion_id="AC-001",
        )
    if referenced_kind is EvidenceKind.PROCESS_LOG:
        referenced = store.record_process_log(
            "application diagnostic",
            producer="test",
            criterion_id=referenced_criterion_id,
        )
    elif referenced_kind is EvidenceKind.SCREENSHOT:
        referenced = store.record_bytes(
            kind=EvidenceKind.SCREENSHOT,
            data=b"png",
            media_type="image/png",
            producer="test",
            criterion_id=referenced_criterion_id,
        )
    else:
        referenced = store.record_json(
            kind=EvidenceKind.BROWSER_OBSERVATION,
            payload={
                "criterion_id": "AC-001",
                "reason": "browser outcome",
                "verdict": verdict.value,
            },
            producer="test",
            criterion_id=referenced_criterion_id,
        )
    manifest_path = store.write_manifest()
    plan = VerificationPlan(
        schema_version=1,
        task="Inspect evidence authority",
        criteria=(AcceptanceCriterion(id="AC-001", description="Greeting appears"),),
    )
    receipt = build_receipt_v2(
        plan=plan,
        results=(
            VerificationResult(
                criterion_id="AC-001",
                verdict=verdict,
                reason="fixture outcome",
                evidence_refs=(referenced.relative_path,),
            ),
        ),
        completed=verdict is not Verdict.UNKNOWN,
        environment=EnvironmentMetadataV2(
            donewitness_version="0.1.0.dev0",
            python_version="3.14.3",
            platform="test",
            playwright_version="1.61.0",
        ),
        source_provenance=SourceProvenance(
            kind="unavailable",
            reason="Fixture is not a source checkout",
        ),
        evidence_manifest_digest=sha256_file(manifest_path),
        limitations=("Fixture-derived run.",),
    )
    (run_dir / "receipt.json").write_text(
        render_receipt_json(receipt),
        encoding="utf-8",
    )
    return run_dir


def test_intact_v2_run_inspects_successfully(tmp_path: Path) -> None:
    run_dir = make_run(tmp_path / "run")

    inspection = inspect_run_directory(run_dir)

    assert inspection.receipt.overall_verdict is Verdict.PASS
    assert inspection.receipt.schema_version == 2


def test_intact_v3_run_uses_the_same_evidence_authority(tmp_path: Path) -> None:
    run_dir = make_run(tmp_path / "run-v3")
    receipt = load_receipt(run_dir / "receipt.json")
    assert isinstance(receipt, ProofReceiptV2)
    payload = receipt.model_dump()
    payload["schema_version"] = 3
    payload["execution"] = {"isolation_mode": "none"}
    receipt_v3 = ProofReceiptV3.model_validate(payload)
    (run_dir / "receipt.json").write_text(
        render_receipt_json(receipt_v3),
        encoding="utf-8",
    )

    inspection = inspect_run_directory(run_dir)

    assert inspection.receipt.overall_verdict is Verdict.PASS
    assert inspection.receipt.schema_version == 3


def make_source_aware_run(run_dir: Path, schema_version: Literal[4, 5]) -> Path:
    make_run(run_dir)
    json_path = run_dir / "receipt.json"
    payload = load_receipt(json_path).model_dump()
    payload.update(
        schema_version=schema_version,
        task="Inspect a UTF-8 receipt 检查回执",
        execution={"isolation_mode": "none"},
        source_selection={"mode": "current_worktree"},
        plan_source={"kind": "external"},
    )
    receipt_type = ProofReceiptV4 if schema_version == 4 else ProofReceiptV5
    receipt = receipt_type.model_validate(payload)
    json_path.write_bytes(render_receipt_json(receipt).encode("utf-8"))
    text_path = run_dir / "receipt.txt"
    text_path.write_bytes(render_receipt_text(receipt).encode("utf-8"))
    return text_path


def test_moved_v5_bundle_checks_text_without_modifying_files(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = tmp_path / "run"
    make_source_aware_run(run_dir, 5)
    moved = run_dir.rename(tmp_path / "moved")
    original_files = {p: p.read_bytes() for p in moved.rglob("*") if p.is_file()}

    assert main(["inspect", "--run-dir", str(moved)]) == EXIT_SUCCESS

    captured = capsys.readouterr()
    assert "Verdict: PASS" in captured.out
    assert "Integrity: OK" in captured.out
    assert "Receipt schema: 5" in captured.out
    assert captured.err == ""
    assert {p: p.read_bytes() for p in moved.rglob("*") if p.is_file()} == original_files


@pytest.mark.parametrize("include_unchecked_text", [False, True])
def test_historical_v4_preserves_inspection_contract(
    tmp_path: Path,
    capsys: CaptureFixture[str],
    include_unchecked_text: bool,
) -> None:
    run_dir = tmp_path / "v4"
    text_path = make_source_aware_run(run_dir, 4)
    if include_unchecked_text:
        text_path.write_bytes(b"historical text with different bytes")
    else:
        text_path.unlink()

    assert main(["inspect", "--run-dir", str(run_dir)]) == EXIT_SUCCESS

    captured = capsys.readouterr()
    assert "Verdict: PASS" in captured.out
    assert "Integrity: OK" in captured.out
    assert "Receipt schema: 4" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize(
    ("alteration", "diagnostic"),
    [
        ("missing", "does not exist"),
        ("directory", "is not a safe regular file"),
        ("crlf", "does not match"),
        ("extra bytes", "does not match"),
        ("content", "does not match"),
    ],
)
def test_v5_inspect_reports_bad_text_receipt_without_echoing_content(
    tmp_path: Path,
    capsys: CaptureFixture[str],
    alteration: str,
    diagnostic: str,
) -> None:
    run_dir = tmp_path / "run"
    text_path = make_source_aware_run(run_dir, 5)
    original = text_path.read_bytes()
    if alteration == "missing":
        text_path.unlink()
    elif alteration == "directory":
        text_path.unlink()
        text_path.mkdir()
    elif alteration == "crlf":
        text_path.write_bytes(original.replace(b"\n", b"\r\n"))
    elif alteration == "extra bytes":
        text_path.write_bytes(original + b"\xff")
    else:
        text_path.write_bytes(original.replace(b"PASS", b"FAIL", 1))

    assert main(["inspect", "--run-dir", str(run_dir)]) == EXIT_UNKNOWN

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "integrity warning" in captured.err
    assert "receipt.txt" in captured.err
    assert diagnostic in captured.err
    assert "DONEWITNESS PROOF RECEIPT" not in captured.err
    assert "Verdict:" not in captured.err


def test_v5_rejects_symlink_to_matching_text_outside_run(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = tmp_path / "run"
    text_path = make_source_aware_run(run_dir, 5)
    outside = text_path.rename(tmp_path / "outside.txt")
    try:
        text_path.symlink_to(outside)
    except OSError:
        pytest.skip("file symlinks are not available on this host")

    assert main(["inspect", "--run-dir", str(run_dir)]) == EXIT_UNKNOWN

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "receipt.txt) is not a safe regular file" in captured.err
    assert outside.name not in captured.err


def test_v5_reports_unreadable_text_with_no_os_error_details(
    tmp_path: Path,
    capsys: CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_dir = tmp_path / "run"
    text_path = make_source_aware_run(run_dir, 5)
    open_file = os.open

    def deny_text_open(path: Path, flags: int) -> int:
        if path == text_path.resolve():
            raise PermissionError("internal error detail")
        return open_file(path, flags)

    with monkeypatch.context() as patches:
        patches.setattr("donewitness.inspection.os.open", deny_text_open)
        assert main(["inspect", "--run-dir", str(run_dir)]) == EXIT_UNKNOWN

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "receipt.txt) could not be read" in captured.err
    assert "internal error detail" not in captured.err


def test_cli_inspect_reports_valid_run(tmp_path: Path, capsys: CaptureFixture[str]) -> None:
    run_dir = make_run(tmp_path / "run")

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_SUCCESS
    assert "Verdict: PASS" in captured.out
    assert "Integrity: OK" in captured.out
    assert "Receipt schema: 2" in captured.out
    assert "Manifest: sha256:" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize("verdict", [Verdict.PASS, Verdict.FAIL])
def test_conclusive_receipt_cannot_use_global_process_log(
    tmp_path: Path,
    capsys: CaptureFixture[str],
    verdict: Verdict,
) -> None:
    run_dir = make_authority_run(
        tmp_path / "run",
        verdict=verdict,
        referenced_kind=EvidenceKind.PROCESS_LOG,
        referenced_criterion_id=None,
        include_unreferenced_observation=True,
    )

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_UNKNOWN
    assert "integrity warning" in captured.err
    assert "not assigned to its criterion" in captured.err
    assert "Integrity: OK" not in captured.out


@pytest.mark.parametrize("verdict", [Verdict.PASS, Verdict.FAIL])
def test_conclusive_receipt_requires_referenced_browser_observation(
    tmp_path: Path,
    capsys: CaptureFixture[str],
    verdict: Verdict,
) -> None:
    run_dir = make_authority_run(
        tmp_path / "run",
        verdict=verdict,
        referenced_kind=EvidenceKind.SCREENSHOT,
        referenced_criterion_id="AC-001",
        include_unreferenced_observation=True,
    )

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_UNKNOWN
    assert "integrity warning" in captured.err
    assert "lacks a referenced browser observation" in captured.err
    assert "Integrity: OK" not in captured.out


@pytest.mark.parametrize("verdict", [Verdict.PASS, Verdict.FAIL])
def test_conclusive_receipt_with_referenced_browser_observation_is_valid(
    tmp_path: Path,
    capsys: CaptureFixture[str],
    verdict: Verdict,
) -> None:
    run_dir = make_authority_run(
        tmp_path / "run",
        verdict=verdict,
        referenced_kind=EvidenceKind.BROWSER_OBSERVATION,
        referenced_criterion_id="AC-001",
    )

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_SUCCESS
    assert f"Verdict: {verdict.value}" in captured.out
    assert "Integrity: OK" in captured.out
    assert captured.err == ""


def test_unknown_receipt_may_reference_global_process_log(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = make_authority_run(
        tmp_path / "run",
        verdict=Verdict.UNKNOWN,
        referenced_kind=EvidenceKind.PROCESS_LOG,
        referenced_criterion_id=None,
    )

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_SUCCESS
    assert "Verdict: UNKNOWN" in captured.out
    assert "Integrity: OK" in captured.out
    assert captured.err == ""


def test_cli_inspect_manifest_mismatch_is_integrity_warning(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = make_run(tmp_path / "run")
    manifest_path = run_dir / "evidence-manifest.json"
    manifest_path.write_bytes(manifest_path.read_bytes() + b" ")

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_UNKNOWN
    assert "integrity warning" in captured.err
    assert "does not match" in captured.err
    assert "Verdict:" not in captured.out


def test_cli_inspect_artifact_tampering_is_integrity_warning(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = make_run(tmp_path / "run")
    artifact_path = next((run_dir / "artifacts").iterdir())
    artifact_path.write_bytes(b"tampered")

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_UNKNOWN
    assert "integrity warning" in captured.err
    assert "mismatch" in captured.err


def test_cli_inspect_invalid_path_and_v1_receipt_are_usage_errors(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    missing_exit = main(["inspect", "--run-dir", str(tmp_path / "missing")])
    missing_output = capsys.readouterr()
    v1_run = tmp_path / "v1"
    v1_run.mkdir()
    golden = Path(__file__).parent / "golden" / "pass.json"
    (v1_run / "receipt.json").write_bytes(golden.read_bytes())
    v1_exit = main(["inspect", "--run-dir", str(v1_run)])
    v1_output = capsys.readouterr()

    assert missing_exit == EXIT_USAGE
    assert "does not exist" in missing_output.err
    assert v1_exit == EXIT_USAGE
    assert "schema 1" in v1_output.err


def test_cli_inspect_malformed_receipt_is_usage_error(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = tmp_path / "malformed"
    run_dir.mkdir()
    (run_dir / "receipt.json").write_text("{", encoding="utf-8")

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_USAGE
    assert "malformed or unsupported" in captured.err


def test_cli_inspect_rejects_mismatched_criterion_association(
    tmp_path: Path,
    capsys: CaptureFixture[str],
) -> None:
    run_dir = make_run(tmp_path / "run")
    receipt_path = run_dir / "receipt.json"
    receipt = load_receipt(receipt_path)
    assert isinstance(receipt, ProofReceiptV2)
    payload = receipt.model_dump(mode="json")
    payload["criteria"][0]["criterion_id"] = "AC-OTHER"
    receipt_path.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n",
        encoding="utf-8",
    )

    exit_code = main(["inspect", "--run-dir", str(run_dir)])

    captured = capsys.readouterr()
    assert exit_code == EXIT_UNKNOWN
    assert "integrity warning" in captured.err
    assert "unknown receipt criterion" in captured.err
