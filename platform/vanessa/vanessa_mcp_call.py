#!/usr/bin/env python3
"""Call one tool on the project-local Vanessa MCP server."""

from __future__ import annotations

import argparse
import http.client
import json

from mcp_smoke import PROTOCOL, post, sse_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool")
    parser.add_argument("arguments", nargs="?", default="{}")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=48200)
    parser.add_argument("--schema", action="store_true", help="Print the tool input schema without calling it")
    args = parser.parse_args()

    arguments = json.loads(args.arguments)
    connection = http.client.HTTPConnection(args.host, args.port, timeout=180)
    response, body = post(
        connection,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL,
                "capabilities": {},
                "clientInfo": {"name": "ai-tool-1c-call", "version": "0.1"},
            },
        },
    )
    session = response.getheader("mcp-session-id")
    if not session:
        raise RuntimeError("MCP server did not return a session id")
    post(connection, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session)
    if args.schema:
        _, body = post(
            connection,
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            session,
        )
        tools = sse_json(body)["result"]["tools"]
        tool = next((item for item in tools if item["name"] == args.tool), None)
        if tool is None:
            raise RuntimeError(f"MCP tool not found: {args.tool}")
        print(json.dumps(tool, ensure_ascii=False, indent=2))
        return 0
    _, body = post(
        connection,
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": args.tool, "arguments": arguments},
        },
        session,
    )
    print(json.dumps(sse_json(body)["result"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
