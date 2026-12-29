"""Exercise the optional server across a real stdio boundary."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest
from test_e2e import PASS_PLAN, SAMPLE_APP, unused_tcp_port

from donewitness.inspection import inspect_run_directory
from donewitness.plan import load_plan, plan_digest

mcp = pytest.importorskip("mcp")


@asynccontextmanager
async def session(root: Path, *, broken: bool = False) -> AsyncIterator[Any]:
    port = str(unused_tcp_port())
    command = [sys.executable, "app.py", "--port", port, "--pid-file", "started"]
    if broken:
        command = [sys.executable, "-c", "raise SystemExit(1)"]
    params = mcp.StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "donewitness.mcp_server",
            "--workspace-root",
            str(root),
            "--base-url",
            f"http://127.0.0.1:{port}",
            "--app-command",
            *command,
        ],
        env={k: os.environ[k] for k in ("PLAYWRIGHT_BROWSERS_PATH",) if k in os.environ},
    )
    async with mcp.stdio_client(params) as streams, mcp.ClientSession(*streams) as client:
        await client.initialize()
        yield client


async def call(client: Any, name: str, *, error: bool = False, **args: str) -> dict[str, Any]:
    result = (await client.call_tool(name, args)).model_dump(by_alias=True)
    if "structuredContent" in result:
        assert result["isError"] is error, result
        data = result["structuredContent"]
    else:
        data = json.loads(result["content"][0]["text"])
    assert isinstance(data, dict)
    return data


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    root.mkdir()
    shutil.copy(PASS_PLAN, root / "plan.json")
    shutil.copy(SAMPLE_APP, root / "app.py")
    return root


def test_stdio_contract_and_offline_validation(workspace: Path) -> None:
    async def exercise() -> None:
        async with session(workspace) as client:
            schemas = {
                t.name: t.model_dump(by_alias=True)["inputSchema"]
                for t in (await client.list_tools()).tools
            }
            assert set(schemas) == {"validate_plan", "verify", "inspect_run"}
            for name, required in (
                ("validate_plan", {"plan"}),
                ("verify", {"plan", "run_dir"}),
                ("inspect_run", {"run_dir"}),
            ):
                schema = schemas[name]
                assert set(schema["required"]) == required
                optional = set() if name == "inspect_run" else {"expected_digest"}
                assert set(schema["properties"]) == required | optional
                for field in required:
                    assert schema["properties"][field]["type"] == "string"
            valid = await call(client, "validate_plan", plan="plan.json")
            assert valid == {
                "status": "valid",
                "exit_code": 0,
                "schema_version": 2,
                "criteria_count": 1,
                "plan_digest": plan_digest(load_plan(PASS_PLAN)),
            }
            for tool in ("validate_plan", "verify"):
                extra = {"run_dir": "run"} if tool == "verify" else {}
                result = await call(
                    client,
                    tool,
                    plan="plan.json",
                    expected_digest="wrong",
                    error=True,
                    **extra,
                )
                assert result["status"] == "input_error" and result["exit_code"] == 2
            (workspace / "plan.json").write_text("{}")
            invalid = await call(client, "validate_plan", plan="plan.json", error=True)
            assert invalid["status"] == "input_error" and invalid["exit_code"] == 2
            assert not (workspace / "started").exists()
            assert not (workspace / "run").exists()

    asyncio.run(exercise())


def test_rejects_escapes_before_io(workspace: Path) -> None:
    outside = workspace.parent / "outside"
    outside.mkdir()
    shutil.copy(PASS_PLAN, outside / "plan.json")
    (workspace / "link").symlink_to(outside, target_is_directory=True)
    (workspace / "linked.json").symlink_to(outside / "plan.json")

    async def exercise() -> None:
        async with session(workspace) as client:
            for path in ("../outside", str(outside), "link", "nested/.."):
                plan = f"{path}/plan.json"
                run = f"{path}/run"
                for name, args in (
                    ("validate_plan", {"plan": plan}),
                    ("verify", {"plan": plan, "run_dir": "run"}),
                    ("verify", {"plan": "plan.json", "run_dir": run}),
                    ("inspect_run", {"run_dir": run}),
                ):
                    result = await call(client, name, error=True, **args)
                    assert result["status"] == "input_error"
                    assert "workspace" in result["message"]
            result = await call(client, "validate_plan", plan="linked.json", error=True)
            assert "outside" in result["message"]
            assert not (outside / "run").exists()
            assert not (workspace / "started").exists()

    asyncio.run(exercise())


@pytest.mark.parametrize(("verdict", "code"), [("PASS", 0), ("FAIL", 1), ("UNKNOWN", 3)])
def test_verify_and_inspect(workspace: Path, verdict: str, code: int) -> None:
    if verdict == "FAIL":
        # The fixed greeting app only reveals the message for Ada.
        plan = workspace / "plan.json"
        plan.write_text(plan.read_text().replace('"Ada"', '"Bob"'))

    async def exercise() -> None:
        async with session(workspace, broken=verdict == "UNKNOWN") as client:
            verified = await call(client, "verify", plan="plan.json", run_dir="run")
            run = workspace / "run"
            assert verified["verdict"] == verdict and verified["exit_code"] == code
            assert verified["criteria"] == [{"id": "AC-001", "verdict": verdict}]
            assert Path(verified["receipt_json_path"]) == run / "receipt.json"
            assert inspect_run_directory(run).receipt.overall_verdict.value == verdict
            inspected = await call(client, "inspect_run", run_dir="run")
            assert inspected["integrity"] == "OK" and inspected["exit_code"] == 0
            assert inspected["verdict"] == verdict
            (run / "receipt.txt").write_text("edited")
            changed = await call(client, "inspect_run", run_dir="run", error=True)
            assert changed["status"] == "integrity_error" and changed["exit_code"] == 3
            assert "verdict" not in changed

    asyncio.run(exercise())
