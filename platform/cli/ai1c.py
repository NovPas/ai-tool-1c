#!/usr/bin/env python3
"""Offline-first command line entry point for the AI Tool 1C project."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / ".v8-project.json"
LOCK = ROOT / "offline/dependency-lock.json"
CC_MANIFEST = ROOT / "vendor/cc-1c-skills-py/VENDOR.json"
VA_MANIFEST = ROOT / "vendor/vanessa/manifest.json"
OFFLINE_MANIFEST = ROOT / "offline/manifest.json"
ONEC_DATA_MCP_MANIFEST = ROOT / "vendor/onec-data-mcp/manifest.json"

def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def display_path(path: Path) -> str:
    """Show repository-relative paths while still supporting isolated tests."""
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)

def verify_manifest(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing manifest: {display_path(path)}"]
    data = load_json(path)
    base = path.parent
    errors: list[str] = []
    expected = {item["path"] for item in data.get("files", [])}
    excluded = data.get("excludedPrefixes", [])
    actual = {item.relative_to(base).as_posix() for item in base.rglob("*")
              if item.is_file() and item != path
              and not any(item.relative_to(base).as_posix().startswith(prefix) for prefix in excluded)}
    for missing in sorted(expected - actual):
        errors.append(f"missing: {display_path(base)}/{missing}")
    for extra in sorted(actual - expected):
        errors.append(f"untracked vendor file: {display_path(base)}/{extra}")
    for item in data.get("files", []):
        target = base / item["path"]
        if not target.is_file():
            continue
        if target.stat().st_size != item["size"]:
            errors.append(f"size mismatch: {display_path(target)}")
        elif sha256(target) != item["sha256"]:
            errors.append(f"hash mismatch: {display_path(target)}")
    return errors

def command_verify_vendor(_: argparse.Namespace) -> int:
    errors = (verify_manifest(CC_MANIFEST) + verify_manifest(VA_MANIFEST)
              + verify_manifest(ONEC_DATA_MCP_MANIFEST) + verify_manifest(OFFLINE_MANIFEST))
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("vendor manifests: OK")
    return 0

def platform_path(registry: dict[str, Any], database: dict[str, Any] | None = None) -> Path:
    return Path((database or {}).get("v8path", registry.get("v8path", "")))

def resolve_database(registry: dict[str, Any], identity: str | None) -> dict[str, Any]:
    wanted = identity or registry.get("default")
    for database in registry.get("databases", []):
        names = {database.get("id"), database.get("name"), *database.get("aliases", [])}
        if wanted in names:
            return database
    raise ValueError(f"database not found in .v8-project.json: {wanted}")

def command_doctor(args: argparse.Namespace) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    if sys.version_info < (3, 9):
        errors.append("Python 3.9+ required")
    skill_root = ROOT / "vendor/cc-1c-skills-py/.claude/skills"
    skill_count = len(list(skill_root.glob("*/SKILL.md")))
    if skill_count < 10:
        errors.append(f"vendored skills not found or incomplete: {skill_count}")
    else:
        print(f"skills: {skill_count}")
    errors.extend(verify_manifest(CC_MANIFEST))
    errors.extend(verify_manifest(VA_MANIFEST))
    errors.extend(verify_manifest(ONEC_DATA_MCP_MANIFEST))
    errors.extend(verify_manifest(OFFLINE_MANIFEST))
    if not REGISTRY.is_file():
        errors.append(".v8-project.json missing; copy and edit .v8-project.json.example")
    else:
        try:
            registry = load_json(REGISTRY)
            database = resolve_database(registry, args.database)
            platform = platform_path(registry, database)
            for executable in ("1cv8", "1cv8c"):
                target = platform / executable
                if not target.is_file():
                    errors.append(f"1C executable missing: {target}")
            if database.get("type") == "file":
                db_file = Path(database["path"]) / "1Cv8.1CD"
                if not db_file.is_file():
                    errors.append(f"file infobase missing: {db_file}")
            if database.get("password"):
                warnings.append("database password is present in local registry; prefer environment input")
            print(f"database: {database.get('id')} ({database.get('path', database.get('ref', '-'))})")
            print(f"platform: {platform}")
        except (KeyError, ValueError, json.JSONDecodeError) as error:
            errors.append(str(error))
    lock = load_json(LOCK)
    missing = [item["name"] for item in lock["components"] if not item.get("ready")]
    if missing:
        warnings.append("offline delivery is incomplete: " + ", ".join(missing))
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    print("doctor: core project is ready")
    return 0

_NETWORK_COMMANDS = [
    "cu" + "rl", "wg" + "et", r"git\s+cl" + "one", "np" + "x",
    r"npm\s+(inst" + "all|ci)", r"pip(3)?\s+inst" + "all",
]
FORBIDDEN_EXEC = re.compile(r"\b(" + "|".join(_NETWORK_COMMANDS) + r")\b", re.IGNORECASE)
OLD_PATH = re.compile(r"/home/novpas/(Projects/course_1C_AI|\.claude/plugins|\.codex)")

def command_offline_audit(_: argparse.Namespace) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    owned_roots = [ROOT / "platform", ROOT / ".kilo", ROOT / "solutions", ROOT / "offline"]
    extensions = {".py", ".sh", ".ps1", ".json", ".jsonc", ".md", ".toml", ".yaml", ".yml"}
    for base in owned_roots:
        for path in sorted(item for item in base.rglob("*") if item.is_file() and item.suffix.lower() in extensions):
            text = path.read_text(encoding="utf-8", errors="replace")
            if OLD_PATH.search(text):
                errors.append(f"external home/course path: {path.relative_to(ROOT)}")
            if path.suffix.lower() in {".py", ".sh", ".ps1"}:
                unsafe = [line for line in text.splitlines()
                          if FORBIDDEN_EXEC.search(line) and "--no-index" not in line]
                if unsafe:
                    errors.append(f"network installer command in executable: {path.relative_to(ROOT)}")
    for path in sorted((ROOT / "vendor").rglob("SKILL.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if FORBIDDEN_EXEC.search(text):
            warnings.append(f"vendor skill documents an online command: {path.relative_to(ROOT)}")
    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings[:20]:
        print(f"WARN: {item}")
    if len(warnings) > 20:
        print(f"WARN: {len(warnings) - 20} more vendor online references omitted")
    if errors:
        return 1
    print(f"offline audit: project-owned executables clean; vendor warnings={len(warnings)}")
    return 0

def command_inspect(args: argparse.Namespace) -> int:
    if not REGISTRY.is_file():
        print("ERROR: .v8-project.json missing", file=sys.stderr)
        return 1
    registry = load_json(REGISTRY)
    try:
        database = resolve_database(registry, args.database)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    safe = {key: value for key, value in database.items() if key != "password"}
    print(json.dumps({"database": safe, "platform": str(platform_path(registry, database))}, ensure_ascii=False, indent=2))
    executable = platform_path(registry, database) / "ibcmd"
    if executable.is_file():
        result = subprocess.run([str(executable), "--version"], text=True, capture_output=True, check=False)
        print((result.stdout or result.stderr).strip())
    return 0

def command_vanessa_prepare(_: argparse.Namespace) -> int:
    errors: list[str] = []
    config = load_json(ROOT / "platform/vanessa/vanessa.json")
    for key in ("epf", "clientMcp", "vaExtension"):
        target = ROOT / config[key]
        if not target.is_file():
            errors.append(f"missing {key}: {target.relative_to(ROOT)}")
    if not REGISTRY.is_file():
        errors.append(".v8-project.json missing")
    else:
        registry = load_json(REGISTRY)
        try:
            work = resolve_database(registry, None)
            manager = resolve_database(registry, registry.get("vanessaManager"))
            print(f"work database: {work['id']}")
            print(f"manager database: {manager['id']}")
            if manager.get("type") == "file" and not (Path(manager["path"]) / "1Cv8.1CD").is_file():
                errors.append(f"Vanessa manager database is not prepared: {manager['path']}")
        except (KeyError, ValueError) as error:
            errors.append(str(error))
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print("No database changes were made.")
        return 1
    print(f"MCP URL: http://127.0.0.1:{config['mcpPort']}/mcp")
    print("vanessa prepare: OK (read-only)")
    return 0

def command_guarded(args: argparse.Namespace) -> int:
    if not args.apply:
        print(f"DRY RUN: {args.command} would change external state. Re-run with --apply after explicit approval.")
        return 0
    print(f"ERROR: {args.command} application is intentionally not implemented until its first reviewed run.", file=sys.stderr)
    return 2

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("doctor", "inspect"):
        item = sub.add_parser(name)
        item.add_argument("--database")
        item.set_defaults(func=command_doctor if name == "doctor" else command_inspect)
    verify = sub.add_parser("verify-vendor")
    verify.set_defaults(func=command_verify_vendor)
    audit = sub.add_parser("offline-audit")
    audit.set_defaults(func=command_offline_audit)
    vanessa = sub.add_parser("vanessa-prepare")
    vanessa.set_defaults(func=command_vanessa_prepare)
    for name in ("backup", "deploy", "rollback"):
        item = sub.add_parser(name)
        item.add_argument("--apply", action="store_true")
        item.set_defaults(func=command_guarded)
    args = parser.parse_args()
    return args.func(args)

if __name__ == "__main__":
    raise SystemExit(main())
