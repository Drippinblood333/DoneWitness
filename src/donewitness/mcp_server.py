"""Optional stdio adapter. Only the server operator selects the application argv."""

from __future__ import annotations

import argparse
import asyncio
import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from importlib import import_module
from pathlib import Path
from typing import Any

from donewitness.browser import BaseURLValidationError
from donewitness.browser_plan import BrowserVerificationPlan
from donewitness.browser_plan_v3 import BrowserVerificationPlanV3
from donewitness.cli import EXIT_SUCCESS, EXIT_UNKNOWN, EXIT_USAGE, _verification_exit_code
from donewitness.cli_result import build_verify_summary
from donewitness.inspection import InspectionInputError, RunIntegrityError, inspect_run_directory
from donewitness.plan import PlanError, SupportedVerificationPlan, load_plan, plan_digest
from donewitness.run import RunConfigurationError, RunOperationalError, verify_local_application

type Result = dict[str, object]


@dataclass(frozen=True)
class Workspace:
    root: Path
    base_url: str
    app_command: tuple[str, ...]

    def path(self, value: str) -> Path:
        if not value.strip() or ".." in Path(value).parts:
            raise RunConfigurationError("Supply a workspace path without '..'")
        try:
            resolved = (self.root / value).resolve()
        except (OSError, RuntimeError, ValueError) as error:
            raise RunConfigurationError("Cannot resolve workspace path") from error
        if not resolved.is_relative_to(self.root):
            raise RunConfigurationError("Path is outside the workspace")
        return resolved

    def load(self, path: Path, expected_digest: str | None) -> SupportedVerificationPlan:
        plan = load_plan(path)
        if expected_digest is not None and plan_digest(plan) != expected_digest:
            raise RunConfigurationError("Plan digest does not match the reviewed digest")
        return plan

    def validate(self, plan: str, expected_digest: str | None) -> Result:
        checked = self.load(self.path(plan), expected_digest)
        return {
            "status": "valid",
            "exit_code": EXIT_SUCCESS,
            "schema_version": checked.schema_version,
            "criteria_count": len(checked.criteria),
            "plan_digest": plan_digest(checked),
        }

    def verify(self, plan: str, run_dir: str, expected_digest: str | None) -> Result:
        source = self.path(plan)
        target = self.path(run_dir)
        checked = self.load(source, expected_digest)
        if not isinstance(checked, (BrowserVerificationPlan, BrowserVerificationPlanV3)):
            raise RunConfigurationError("Verification requires Plan v2 or v3")
        if not self.app_command:
            raise RunConfigurationError("Start the server with --app-command to enable verify")
        outcome = verify_local_application(
            plan=checked,
            plan_source_path=source,
            invocation_root=self.root,
            run_dir=target,
            base_url=self.base_url,
            app_command=self.app_command,
        )
        receipt = outcome.receipt
        summary = build_verify_summary(
            verdict=receipt.overall_verdict,
            completed=receipt.completed,
            exit_code=_verification_exit_code(receipt.overall_verdict),
            receipt_schema_version=receipt.schema_version,
            receipt_json_path=outcome.receipt_json_path,
            receipt_text_path=outcome.receipt_text_path,
            evidence_manifest_path=outcome.evidence_manifest_path,
        )
        return {
            "status": "verified",
            **asdict(summary),
            "plan_digest": receipt.plan_digest,
            "plan_drift_warning": outcome.plan_drift_warning,
            "criteria": [
                {"id": item.criterion_id, "verdict": item.verdict.value}
                for item in receipt.criteria
            ],
        }

    def inspect(self, run_dir: str) -> Result:
        receipt = inspect_run_directory(self.path(run_dir)).receipt
        return {
            "status": "inspected",
            "integrity": "OK",
            "exit_code": EXIT_SUCCESS,
            "verdict": receipt.overall_verdict.value,
            "receipt_schema_version": receipt.schema_version,
            "evidence_manifest_digest": receipt.evidence_manifest_digest,
            "plan_digest": receipt.plan_digest,
        }


def create_server(workspace: Workspace) -> Any:
    # The optional SDK renamed FastMCP in 2.x. Keep its dynamic API at this boundary.
    sdk = import_module("mcp.server")
    types = import_module("mcp.types")
    server_type = getattr(sdk, "MCPServer", None) or import_module("mcp.server.fastmcp").FastMCP
    server = server_type("DoneWitness")
    supports_structured = (
        "structuredContent" in types.CallToolResult.model_json_schema()["properties"]
    )

    async def respond(operation: Callable[[], Result]) -> Any:
        failed = True
        try:
            # Playwright's sync API must run outside the stdio event loop.
            result = await asyncio.to_thread(operation)
            failed = False
        except (
            PlanError,
            RunConfigurationError,
            InspectionInputError,
            BaseURLValidationError,
        ) as e:
            result = {"status": "input_error", "exit_code": EXIT_USAGE, "message": str(e)[:300]}
        except RunIntegrityError as e:
            result = {
                "status": "integrity_error",
                "exit_code": EXIT_UNKNOWN,
                "message": str(e)[:300],
            }
        except RunOperationalError as e:
            result = {"status": "incomplete", "exit_code": EXIT_UNKNOWN, "message": str(e)[:300]}
        if not supports_structured:
            # Early 1.x clients only understand text blocks.
            return json.dumps(result)
        detail = result.get("message", result.get("verdict", ""))
        text = f"DoneWitness {result['status']} {detail}".strip()
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            structuredContent=result,
            isError=failed,
        )

    async def validate_plan(plan: str, expected_digest: str | None = None) -> Any:
        """Check a workspace plan and optional digest without launching an app."""
        return await respond(lambda: workspace.validate(plan, expected_digest))

    async def verify(plan: str, run_dir: str, expected_digest: str | None = None) -> Any:
        """Run a reviewed plan against the configured app in a new or empty workspace run_dir."""
        return await respond(lambda: workspace.verify(plan, run_dir, expected_digest))

    async def inspect_run(run_dir: str) -> Any:
        """Check a workspace run's integrity independently of its acceptance verdict."""
        return await respond(lambda: workspace.inspect(run_dir))

    for tool in (validate_plan, verify, inspect_run):
        server.add_tool(tool)
    return server


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="donewitness-mcp", description=__doc__)
    parser.add_argument("--workspace-root", type=Path, default=Path.cwd())
    parser.add_argument("--base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--app-command", nargs=argparse.REMAINDER, help="app argv, must be last")
    args = parser.parse_args(argv)
    try:
        root = args.workspace_root.resolve(strict=True)
        if not root.is_dir():
            parser.error("--workspace-root must be an existing directory")
    except (OSError, RuntimeError):
        parser.error("cannot resolve --workspace-root")
    try:
        server = create_server(Workspace(root, args.base_url, tuple(args.app_command or ())))
    except ModuleNotFoundError as error:
        if error.name != "mcp":
            raise
        parser.error("install the DoneWitness [mcp] extra to use this command")
    server.run(transport="stdio")
    return EXIT_SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
