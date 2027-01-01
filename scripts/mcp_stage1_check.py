"""Exercise the Phase 1 expense checks through the installed MCP stdio server."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import socket
import sys
import tempfile
import tomllib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import mcp

ROOT = Path(__file__).resolve().parents[1]
PLAN = "examples/expenses.plan.json"
APP = "examples/expenses_app.py"
DIGEST = "sha256:a77ba00a1060193f2c9453940515921e46f2bbcebfedf0c02cb3dfb5b0dcf077"


def check_snippets() -> None:
    adapters = ROOT / "adapters"
    claude = json.loads((adapters / "claude-code/.mcp.json").read_bytes())
    codex = tomllib.loads((adapters / "codex/config.toml").read_text(encoding="utf-8"))
    agy = json.loads((adapters / "antigravity/mcp_config.json").read_bytes())
    expected = {
        "command": "/work/DoneWitness/.venv/bin/donewitness-mcp",
        "args": [
            "--workspace-root", "/work/DoneWitness",
            "--base-url", "http://127.0.0.1:8765",
            "--app-command", "/work/DoneWitness/.venv/bin/python", APP,
        ],
    }
    if claude["mcpServers"]["donewitness"] != {"type": "stdio", **expected}:
        raise ValueError("Unexpected Claude Code server configuration")
    if codex["mcp_servers"]["donewitness"] != expected:
        raise ValueError("Unexpected Codex server configuration")
    if agy["mcpServers"]["donewitness"] != expected:
        raise ValueError("Unexpected Antigravity server configuration")
    print("PASS  All three snippets specify the same local command and arguments")


@asynccontextmanager
async def session(root: Path, case: str) -> AsyncIterator[mcp.ClientSession]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    app = [APP, "--port", str(port)]
    if case == "fake-save":
        app.extend(["--fault", "fake-save"])
    elif case == "startup":
        # A positive control proves this command leaves a marker before failing startup.
        app = ["-c", "from pathlib import Path; Path('started').touch(); raise SystemExit(1)"]
    params = mcp.StdioServerParameters(
        command=str(Path(sys.executable).with_name("donewitness-mcp")),
        args=[
            "--workspace-root", str(root),
            "--base-url", f"http://127.0.0.1:{port}",
            "--app-command", sys.executable, *app,
        ],
        env={k: os.environ[k] for k in ("PLAYWRIGHT_BROWSERS_PATH",) if k in os.environ},
    )
    async with mcp.stdio_client(params) as streams, mcp.ClientSession(*streams) as client:
        await client.initialize()
        yield client


async def check_call(
    client: mcp.ClientSession, tool: str, args: dict[str, str], **expected: object
) -> None:
    label = f"{tool} {args.get('run_dir', PLAN)}"
    response = (await client.call_tool(tool, args)).model_dump(by_alias=True)
    data = response.get("structuredContent")
    if data is None:
        data = json.loads(response["content"][0]["text"])
    elif response["isError"] is not (expected["status"] in {"input_error", "integrity_error"}):
        raise ValueError(f"{label}: unexpected isError={response['isError']}")
    for key, value in expected.items():
        if key not in data or data[key] != value:
            raise ValueError(f"{label}: expected {key}={value}, got {data.get(key)!r}")
    if "verdict" not in expected and "verdict" in data:
        raise ValueError(f"{label}: unexpected verdict")
    detail = data["plan_digest"] if tool == "validate_plan" else data.get("verdict", "no verdict")
    print(f"PASS  {label}: {data['status']} {detail} (exit {data['exit_code']})", flush=True)


async def exercise(root: Path) -> None:
    (root / "examples").mkdir()
    for path in (PLAN, APP):
        shutil.copyfile(ROOT / path, root / path)
    reviewed = {"plan": PLAN, "expected_digest": DIGEST}
    receipt = {"receipt_schema_version": 5, "plan_digest": DIGEST}
    for run, verdict, code in (("working", "PASS", 0), ("fake-save", "FAIL", 1)):
        async with session(root, run) as client:
            if run == "working":
                names = {tool.name for tool in (await client.list_tools()).tools}
                if names != {"validate_plan", "verify", "inspect_run"}:
                    raise ValueError(f"Unexpected tools: {sorted(names)}")
                print("PASS  list_tools:", ", ".join(sorted(names)))
                await check_call(
                    client, "validate_plan", reviewed, status="valid", exit_code=0,
                    schema_version=3, criteria_count=3, plan_digest=DIGEST,
                )
            await check_call(
                client, "verify", {**reviewed, "run_dir": run},
                status="verified", exit_code=code, verdict=verdict, output_schema_version=1,
                completed=True, plan_drift_warning=None,
                criteria=[
                    {"id": "AC-VALIDATION", "verdict": "PASS"},
                    {"id": "AC-TOTAL", "verdict": "PASS"},
                    {"id": "AC-PERSISTENCE", "verdict": verdict},
                ],
                **receipt,
            )
            await check_call(
                client, "inspect_run", {"run_dir": run},
                status="inspected", exit_code=0, integrity="OK", verdict=verdict, **receipt,
            )
            if run == "working":
                copy = shutil.copytree(root / run, root / "edited")
                with (copy / "receipt.txt").open("a", encoding="utf-8") as stream:
                    stream.write("edited\n")
                await check_call(
                    client, "inspect_run", {"run_dir": "edited"},
                    status="integrity_error", exit_code=3,
                )

    async with session(root, "startup") as client:
        await check_call(
            client, "verify",
            {"plan": PLAN, "run_dir": "mismatch", "expected_digest": "sha256:" + "0" * 64},
            status="input_error", exit_code=2,
        )
        if (root / "started").exists() or (root / "mismatch").exists():
            raise ValueError("Digest mismatch started the app or created a run directory")
        await check_call(
            client, "verify", {**reviewed, "run_dir": "startup"},
            status="verified", exit_code=3, verdict="UNKNOWN", output_schema_version=1,
            completed=False, **receipt,
        )
        if not (root / "started").is_file():
            raise ValueError("Startup control did not execute")
        print("PASS  Only the matching digest allowed startup")


if __name__ == "__main__":
    try:
        check_snippets()
        with tempfile.TemporaryDirectory(prefix="donewitness-stage1-") as directory:
            asyncio.run(exercise(Path(directory)))
    except Exception:
        print("FAIL  Phase 1 MCP protocol checks (exit 1)", file=sys.stderr)
        raise
    print("PASS  Phase 1 MCP protocol checks (exit 0)")
