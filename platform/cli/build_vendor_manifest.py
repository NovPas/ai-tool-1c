#!/usr/bin/env python3
"""Generate deterministic SHA-256 manifests for vendored components."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def entries(base: Path, manifest_name: str, excluded: list[str] | None = None) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for path in sorted(item for item in base.rglob("*") if item.is_file()):
        if path.name == manifest_name:
            continue
        relative = path.relative_to(base).as_posix()
        if any(relative.startswith(prefix) for prefix in (excluded or [])):
            continue
        result.append({"path": relative, "size": path.stat().st_size, "sha256": sha256(path)})
    return result

def write_manifest(base: Path, name: str, metadata: dict[str, object]) -> None:
    target = base / name
    payload = {**metadata, "files": entries(base, name, metadata.get("excludedPrefixes", []))}
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {target.relative_to(ROOT)} ({len(payload['files'])} files)")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Generate every project manifest")
    args = parser.parse_args()
    if not args.all:
        parser.error("use --all")
    write_manifest(ROOT / "vendor/cc-1c-skills-py", "VENDOR.json", {
        "schemaVersion": 1,
        "name": "cc-1c-skills-py",
        "source": "https://github.com/Nikolay-Shirokov/cc-1c-skills",
        "sourceCommit": "b024bf7291658584ea6c1581e253771d7b90f0f1",
        "runtime": "python",
        "license": "MIT",
        "localChanges": "none"
    })
    write_manifest(ROOT / "vendor/vanessa", "manifest.json", {
        "schemaVersion": 1,
        "name": "vanessa-offline-kit",
        "components": [
            {"name": "vanessa-automation", "version": "1.2.043.45", "tagCommit": "a9625b83adfe0612da2adf750d82ca7993d73a70", "license": "BSD-3-Clause"},
            {"name": "onec-client-mcp-devkit", "version": "0.6.6", "tagCommit": "9e0459106f9fd3649b72ed222a0da434a72bc7ca", "license": "LGPL-3.0"},
            {"name": "VAExtension", "version": "1.32"}
        ]
    })
    write_manifest(ROOT / "vendor/onec-data-mcp", "manifest.json", {
        "schemaVersion": 1,
        "name": "onec-data-mcp-runtime",
        "sourceLock": "platform/onec-data/mcp/package-lock.json",
        "platform": "portable-javascript",
        "localChanges": "production dependencies only"
    })
    write_manifest(ROOT / "offline", "manifest.json", {
        "schemaVersion": 1,
        "name": "windows-x64-offline-kit",
        "platform": "windows-x64",
        "generatedFrom": "offline/dependency-lock.json",
        "excludedPrefixes": ["runtime/"]
    })
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
