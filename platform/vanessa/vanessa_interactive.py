#!/usr/bin/env python3
"""Prepare the project-local Vanessa MCP stand; start/stop require --apply."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / ".v8-project.json"
CONFIG = ROOT / "platform/vanessa/vanessa.json"
STATE = ROOT / "runtime/reports/vanessa-mcp"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def database(registry: dict[str, Any], identity: str) -> dict[str, Any]:
    for item in registry.get("databases", []):
        if identity in {item.get("id"), item.get("name"), *item.get("aliases", [])}:
            return item
    raise RuntimeError(f"Database not found: {identity}")


def connection(item: dict[str, Any]) -> list[str]:
    if item.get("type") == "file":
        return ["/F", str(item["path"])]
    if item.get("type") == "server":
        return ["/S", f'{item["server"]}\\{item["ref"]}']
    raise RuntimeError(f"Unsupported database type: {item.get('type')}")


def authentication(item: dict[str, Any]) -> list[str]:
    user = item.get("user")
    return ["/N", str(user)] if user else []


def marker(item: dict[str, Any]) -> str:
    return str(item.get("path") or item.get("ref") or item["id"])


def commands() -> tuple[list[str], list[str], dict[str, Any]]:
    registry, config = load(REGISTRY), load(CONFIG)
    work = database(registry, registry["default"])
    manager = database(registry, registry["vanessaManager"])
    client = Path(work.get("v8path", registry["v8path"])) / "1cv8c"
    epf = ROOT / config["epf"]
    params = ROOT / config["mcpParams"]
    required = [client, epf, params]
    for item in (work, manager):
        if item.get("type") == "file":
            required.append(Path(item["path"]) / "1Cv8.1CD")
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise RuntimeError("Required files are missing: " + ", ".join(missing))
    test = [str(client), "ENTERPRISE", *connection(work), *authentication(work),
            "/TESTCLIENT", "-TPort", str(config["testClientPort"]), "/Lru", "/VLru",
            "/DisableStartupDialogs", "/DisableStartupMessages"]
    command = ("QuietInstallVanessaExt;DisableFirstRunHelper;runMcp;"
               + f'mcpPort={config["mcpPort"]};VAParams={params}')
    manager_cmd = [str(client), "ENTERPRISE", *connection(manager), *authentication(manager),
                   "/TESTMANAGER", "/Lru", "/VLru", "/DisableStartupDialogs", "/DisableStartupMessages",
                   "/Execute", str(epf), "/C", command, "/Out", str(STATE / "manager.log")]
    return test, manager_cmd, {**config, "workMarker": marker(work), "managerMarker": marker(manager)}


def pid_path(name: str) -> Path:
    return STATE / f"{name}.pid"


def read_pid(name: str) -> int | None:
    try:
        return int(pid_path(name).read_text(encoding="utf-8").strip())
    except (FileNotFoundError, ValueError):
        return None


def matches(pid: int | None, expected: str) -> bool:
    if not pid:
        return False
    try:
        data = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
    except (FileNotFoundError, PermissionError):
        return False
    return expected in data


def port_open(port: int) -> bool:
    try:
        with socket.socket() as probe:
            probe.settimeout(0.25)
            return probe.connect_ex(("127.0.0.1", port)) == 0
    except PermissionError:
        return False


def stop_one(name: str, expected: str) -> None:
    pid = read_pid(name)
    if not matches(pid, expected):
        pid_path(name).unlink(missing_ok=True)
        return
    assert pid is not None
    os.killpg(pid, signal.SIGTERM)
    for _ in range(20):
        if not matches(pid, expected):
            break
        time.sleep(0.25)
    if matches(pid, expected):
        os.killpg(pid, signal.SIGKILL)
    pid_path(name).unlink(missing_ok=True)


def prepare() -> int:
    test, manager, config = commands()
    print(json.dumps({"testClient": test, "manager": manager,
                      "mcpUrl": f'http://127.0.0.1:{config["mcpPort"]}/mcp'},
                     ensure_ascii=False, indent=2))
    print("Prepared only; no 1C process was started.")
    return 0


def status() -> int:
    _, _, config = commands()
    rows = (("test-client", config["workMarker"], config["testClientPort"]),
            ("manager", config["managerMarker"], config["mcpPort"]))
    healthy = True
    for name, expected, port in rows:
        pid = read_pid(name)
        running, listening = matches(pid, expected), port_open(port)
        print(f"{name}: pid={pid or '-'} running={running} port={port} listening={listening}")
        healthy = healthy and running and listening
    return 0 if healthy else 1


def start() -> int:
    test_cmd, manager_cmd, config = commands()
    if port_open(config["mcpPort"]) or port_open(config["testClientPort"]):
        raise RuntimeError("Selected Vanessa ports are already in use")
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "commands.json").write_text(json.dumps({"testClient": test_cmd, "manager": manager_cmd},
                                                     ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (STATE / "test-client.console.log").open("ab") as log:
        test = subprocess.Popen(test_cmd, stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
    pid_path("test-client").write_text(f"{test.pid}\n", encoding="utf-8")
    time.sleep(3)
    with (STATE / "manager.console.log").open("ab") as log:
        manager = subprocess.Popen(manager_cmd, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
    pid_path("manager").write_text(f"{manager.pid}\n", encoding="utf-8")
    deadline = time.monotonic() + 90
    last_smoke_error = "MCP smoke was not attempted"
    while time.monotonic() < deadline:
        if port_open(config["mcpPort"]) and port_open(config["testClientPort"]):
            smoke = subprocess.run(
                [sys.executable, str(ROOT / "platform/vanessa/mcp_smoke.py"),
                 "--port", str(config["mcpPort"]), "--profile", str(config["profile"]), "--compact"],
                text=True, capture_output=True, check=False, timeout=20,
            )
            if smoke.returncode == 0:
                print(smoke.stdout.strip())
                print(f'Vanessa MCP ready: http://127.0.0.1:{config["mcpPort"]}/mcp')
                return 0
            last_smoke_error = (smoke.stderr or smoke.stdout).strip()
        if test.poll() is not None or manager.poll() is not None:
            break
        time.sleep(1)
    stop_one("manager", config["managerMarker"])
    stop_one("test-client", config["workMarker"])
    raise RuntimeError(f"Vanessa stand did not become ready: {last_smoke_error}; inspect {STATE}")


def stop() -> int:
    _, _, config = commands()
    stop_one("manager", config["managerMarker"])
    stop_one("test-client", config["workMarker"])
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not port_open(config["mcpPort"]) and not port_open(config["testClientPort"]):
            break
        time.sleep(0.25)
    if port_open(config["mcpPort"]) or port_open(config["testClientPort"]):
        raise RuntimeError("Vanessa processes stopped but selected ports are still in use")
    print("Vanessa MCP processes stopped")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "status", "start", "stop"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            return prepare()
        if args.command == "status":
            return status()
        if not args.apply:
            print(f"DRY RUN: {args.command} requires --apply after explicit approval.")
            return 0
        return start() if args.command == "start" else stop()
    except (FileNotFoundError, KeyError, RuntimeError, subprocess.TimeoutExpired,
            json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
