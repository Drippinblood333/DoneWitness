"""DeepSeek Chat Completions tool calls backed by the local DoneWitness stdio server."""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
from http.client import HTTPException, HTTPSConnection
from itertools import count
from pathlib import Path
from typing import Any
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
PLAN = "examples/expenses.plan.json"
DIGEST = "sha256:a77ba00a1060193f2c9453940515921e46f2bbcebfedf0c02cb3dfb5b0dcf077"
PROTOCOL = "2025-11-25"
type Message = dict[str, Any]


class ExampleError(Exception):
    """An actionable error safe to display without exposing provider data."""


def tool(name: str, description: str, *required: str) -> Message:
    properties: Message = {key: {"type": "string"} for key in required}
    if "plan" in required:
        properties["expected_digest"] = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    tool("validate_plan", "Validate the reviewed plan and digest without execution.", "plan"),
    tool(
        "verify", "Run the plan against the configured app in a fresh directory.", "plan", "run_dir"
    ),
    tool("inspect_run", "Check the recorded verdict and evidence integrity.", "run_dir"),
]


def server(fault: str) -> subprocess.Popen[str]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    app = [sys.executable, "examples/expenses_app.py", "--port", str(port)]
    if fault == "fake-save":
        app.extend(["--fault", "fake-save"])
    return subprocess.Popen(
        [
            str(Path(sys.executable).with_name("donewitness-mcp")),
            "--workspace-root",
            str(ROOT),
            "--base-url",
            f"http://127.0.0.1:{port}",
            "--app-command",
            *app,
        ],
        env={
            k: os.environ[k]
            for k in ("HOME", "PATH", "PLAYWRIGHT_BROWSERS_PATH")
            if k in os.environ
        },
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        encoding="utf-8",
    )


class Stdio:
    """One outstanding JSON-RPC request at a time."""

    def __init__(self, process: subprocess.Popen[str]) -> None:
        self.process = process
        self.ids = count(1)
        result = self.request(
            "initialize",
            {
                "protocolVersion": PROTOCOL,
                "capabilities": {},
                "clientInfo": {"name": "donewitness-example", "version": "1"},
            },
        )
        if result["protocolVersion"] != PROTOCOL:
            raise ExampleError("Unsupported MCP protocol")
        self.send({"method": "notifications/initialized"})

    def send(self, message: Message) -> None:
        print(json.dumps({"jsonrpc": "2.0", **message}), file=self.process.stdin, flush=True)

    def request(self, method: str, params: Message) -> Message:
        request_id = next(self.ids)
        self.send({"id": request_id, "method": method, "params": params})
        assert self.process.stdout is not None
        for line in self.process.stdout:
            reply = json.loads(line)
            if "id" not in reply and "method" in reply:
                continue  # Notification
            if reply.get("id") != request_id or "error" in reply:
                raise ExampleError(f"MCP request failed: {method}")
            result: Message = reply["result"]
            return result
        raise ExampleError("MCP server closed stdout")


def dispatch(client: Stdio, call: Message, name: str, approved: dict[str, str]) -> Message:
    function = call["function"]
    if (
        call["type"] != "function"
        or function["name"] != name
        or json.loads(function["arguments"]) != approved
    ):
        raise ExampleError(f"Expected {name} with the approved arguments")
    result = client.request("tools/call", {"name": name, "arguments": approved})
    data: Message | None = result.get("structuredContent")
    if data is None:
        data = json.loads(result["content"][0]["text"])
    if not isinstance(data, dict):
        raise ExampleError(f"Missing result for {name}")
    print(name, json.dumps(data), flush=True)
    if result.get("isError") or data["status"] in {"input_error", "incomplete", "integrity_error"}:
        raise SystemExit(2 if data["status"] == "input_error" else 3)
    return data


def complete(model: str, messages: list[Message]) -> Message:
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        raise ExampleError("Set DEEPSEEK_API_KEY for --live")
    connection = HTTPSConnection("api.deepseek.com", timeout=60)
    try:
        body = json.dumps({"model": model, "messages": messages, "tools": TOOLS})
        connection.request(
            "POST",
            "/chat/completions",
            body,
            {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
        )
        response = connection.getresponse()
        if response.status != 200:
            raise ExampleError(f"DeepSeek HTTP {response.status}")
        message: Message = json.load(response)["choices"][0]["message"]
        return message
    finally:
        connection.close()


def run(client: Stdio, model: str | None) -> int:
    reviewed = {"plan": PLAN, "expected_digest": DIGEST}
    run_dir = {"run_dir": f".donewitness/deepseek-{uuid4().hex}"}
    steps = {
        "validate_plan": reviewed,
        "verify": {**reviewed, **run_dir},
        "inspect_run": run_dir,
    }
    prompt = (
        "Call validate_plan, verify and inspect_run in order, one call per turn. "
        "Inspect even on FAIL or UNKNOWN. Do not judge the app. Use these exact arguments: "
        + json.dumps(steps)
    )
    messages: list[Message] = [{"role": "user", "content": prompt}]

    def step(name: str) -> Message:
        args = steps[name]
        if model is None:
            mock_call = {
                "id": f"call_{name}",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
            assistant: Message = {"role": "assistant", "tool_calls": [mock_call]}
        else:
            assistant = complete(model, messages)
        if not isinstance(assistant, dict) or len(assistant.get("tool_calls") or []) != 1:
            raise ExampleError(f"Expected one tool call for {name}")
        call = assistant["tool_calls"][0]
        data = dispatch(client, call, name, args)
        if data["plan_digest"] != DIGEST:
            raise ExampleError("Plan digest mismatch")
        # Send only summary fields. Keep absolute paths and evidence local.
        fields = ("status", "exit_code", "plan_digest", "verdict", "integrity")
        summary = {key: data[key] for key in fields if key in data}
        messages.append(assistant)
        messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(summary)}
        )
        return data

    valid = step("validate_plan")
    if (valid["status"], valid["exit_code"], valid["schema_version"]) != ("valid", 0, 3):
        raise ExampleError("Expected a valid expense plan v3")

    verified = step("verify")
    codes = {"PASS": 0, "FAIL": 1, "UNKNOWN": 3}
    if (
        verified["status"] != "verified"
        or verified["output_schema_version"] != 1
        or verified["receipt_schema_version"] != 5
        or verified["exit_code"] != codes[verified["verdict"]]
        or (verified["verdict"] == "PASS" and verified["completed"] is not True)
    ):
        raise ExampleError("Unexpected verification summary")

    inspected = step("inspect_run")
    if (
        inspected["status"] != "inspected"
        or inspected["exit_code"] != 0
        or inspected["integrity"] != "OK"
        or inspected["receipt_schema_version"] != 5
        or inspected["verdict"] != verified["verdict"]
    ):
        raise ExampleError("Inspection did not confirm the recorded verdict")
    if model is not None:
        complete(model, messages)  # Deliver the last tool result. Ignore model prose.
    return int(verified["exit_code"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true", help="simulate only the model calls")
    mode.add_argument("--live", metavar="MODEL", help="send tool summaries to DeepSeek")
    parser.add_argument("--fault", choices=["none", "fake-save"], default="none")
    options = parser.parse_args()
    with server(options.fault) as process:
        return run(Stdio(process), options.live)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ExampleError as error:
        print(error, file=sys.stderr)
        sys.exit(3)
    except (OSError, HTTPException, KeyError, IndexError, TypeError, ValueError) as error:
        print(f"Example stopped ({type(error).__name__}). No confirmed result.", file=sys.stderr)
        sys.exit(3)
