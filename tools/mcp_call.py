#!/usr/bin/env python3
"""Call one tool on the local Vanessa MCP server without external packages."""

from __future__ import annotations

import argparse
import http.client
import json
import sys
from typing import Any

from mcp_smoke import PROTOCOL, post, sse_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", nargs="?", help="MCP tool name; omit with --list")
    parser.add_argument("--arguments", default="{}", help="Tool arguments as a JSON object")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=48200)
    parser.add_argument("--list", action="store_true", help="Print tool names and input schemas")
    args = parser.parse_args()

    try:
        arguments = json.loads(args.arguments)
        if not isinstance(arguments, dict):
            raise ValueError("--arguments must contain a JSON object")

        connection = http.client.HTTPConnection(args.host, args.port, timeout=30)
        response, body = post(connection, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL,
                "capabilities": {},
                "clientInfo": {"name": "ai-tool-1c-call", "version": "0.1"},
            },
        })
        session = response.getheader("mcp-session-id")
        if not session:
            raise RuntimeError("MCP server did not return a session id")
        post(connection, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session)

        if args.list:
            _, body = post(connection, {
                "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {},
            }, session)
            print(json.dumps(sse_json(body)["result"]["tools"], ensure_ascii=False, indent=2))
            return 0

        if not args.tool:
            raise ValueError("tool name is required unless --list is used")
        _, body = post(connection, {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": args.tool, "arguments": arguments},
        }, session)
        result: dict[str, Any] = sse_json(body)["result"]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result.get("isError") else 0
    except (ConnectionError, OSError, KeyError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
