#!/usr/bin/env python3
"""Verify the local Vanessa MCP handshake and its required tool surface."""

from __future__ import annotations

import argparse
import http.client
import json
import sys
from typing import Any


PROTOCOL = "2025-03-26"
REQUIRED_TOOLS = {
    "check_syntax",
    "execute_form_actions",
    "get_form_element_data",
    "manage_app",
}


def sse_json(body: str) -> dict[str, Any]:
    for line in body.splitlines():
        if line.startswith("data:"):
            return json.loads(line.removeprefix("data:").strip())
    raise ValueError("MCP response contains no SSE data event")


def post(connection: http.client.HTTPConnection, payload: dict[str, Any], session: str | None = None):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": PROTOCOL,
    }
    if session:
        headers["Mcp-Session-Id"] = session
    connection.request("POST", "/mcp", json.dumps(payload), headers)
    response = connection.getresponse()
    body = response.read().decode("utf-8", errors="replace")
    if response.status not in {200, 202, 204}:
        raise RuntimeError(f"HTTP {response.status}: {body[:500]}")
    return response, body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=48200)
    parser.add_argument("--profile", default="AI Tool 1C")
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    try:
        connection = http.client.HTTPConnection(args.host, args.port, timeout=15)
        response, body = post(connection, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": PROTOCOL, "capabilities": {},
                       "clientInfo": {"name": "ai-tool-1c-smoke", "version": "0.1"}},
        })
        initialized = sse_json(body)["result"]
        session = response.getheader("mcp-session-id")
        if not session:
            raise RuntimeError("MCP server did not return a session id")
        post(connection, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session)
        _, body = post(connection, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, session)
        tools = sse_json(body)["result"]["tools"]
        names = {item["name"] for item in tools}
        missing = REQUIRED_TOOLS - names
        if missing:
            raise RuntimeError("required tools are missing: " + ", ".join(sorted(missing)))
        _, body = post(connection, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "manage_test_client",
                       "arguments": {"action": "connect", "profileName": args.profile}},
        }, session)
        connect = sse_json(body)["result"]
        if connect.get("isError"):
            raise RuntimeError("TestClient connect failed: " + json.dumps(connect, ensure_ascii=False)[:500])
        _, body = post(connection, {
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "get_window_list_testclient", "arguments": {}},
        }, session)
        probe = sse_json(body)["result"]
        if probe.get("isError"):
            raise RuntimeError("TestClient probe failed: " + json.dumps(probe, ensure_ascii=False)[:500])
        probe_text = " ".join(item.get("text", "") for item in probe.get("content", []) if item.get("type") == "text")
        print(f"MCP server: {initialized['serverInfo']['name']} {initialized['serverInfo']['version']}")
        print(f"protocol: {initialized['protocolVersion']}")
        print(f"tools: {len(names)}")
        print("required tools: OK")
        print(f"TestClient profile: {args.profile} connected")
        print("TestClient probe: OK")
        if probe_text:
            print("TestClient response: " + probe_text.replace("\n", " ")[:300])
        if not args.compact:
            print("tool names: " + ", ".join(sorted(names)))
        return 0
    except (ConnectionError, OSError, KeyError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
