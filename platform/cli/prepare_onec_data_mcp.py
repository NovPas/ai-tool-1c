#!/usr/bin/env python3
"""Prepare the vendored onec-data-mcp runtime without network access."""

from __future__ import annotations

import argparse
import shutil
import tarfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "vendor/onec-data-mcp/runtime-node-modules.tar.gz"
TARGET = ROOT / "platform/onec-data/mcp/node_modules"


def safe_members(archive: tarfile.TarFile, root: Path):
    for member in archive.getmembers():
        resolved = (root / member.name).resolve()
        if root.resolve() not in resolved.parents and resolved != root.resolve():
            raise RuntimeError(f"unsafe archive member: {member.name}")
        yield member


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace prepared runtime")
    args = parser.parse_args()

    if TARGET.exists() and not args.force:
        print(f"already prepared: {TARGET.relative_to(ROOT)}")
        return 0

    with tempfile.TemporaryDirectory(prefix="onec-data-mcp-") as temp_name:
        temp = Path(temp_name)
        with tarfile.open(ARCHIVE, "r:gz") as archive:
            archive.extractall(temp, members=safe_members(archive, temp), filter="data")
        prepared = temp / "node_modules"
        if not (prepared / "@modelcontextprotocol/sdk/package.json").is_file():
            raise RuntimeError("MCP SDK is missing from the vendored runtime")
        if TARGET.exists():
            shutil.rmtree(TARGET)
        shutil.move(prepared, TARGET)

    print(f"prepared: {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
