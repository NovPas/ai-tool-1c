#!/usr/bin/env python3
"""Add the onec-data HTTP service to an existing 1C Apache publication."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import shutil
import tempfile


SERVICE_NAME = "AIСервисДанных"
ROOT_URL = "objects"


def render_vrd(source: str) -> tuple[str, bool]:
    service_pattern = re.compile(r'<service\s+name="([^"]+)"[\s\S]*?\srootUrl="([^"]+)"', re.MULTILINE)
    services = service_pattern.findall(source)
    for name, root_url in services:
        if name == SERVICE_NAME and root_url == ROOT_URL:
            return source, False
        if name == SERVICE_NAME:
            raise ValueError(f"service {SERVICE_NAME} already exists with rootUrl={root_url}")
        if root_url == ROOT_URL:
            raise ValueError(f"rootUrl={ROOT_URL} is already used by service {name}")

    if source.count("<httpServices>") != 1 or source.count("</httpServices>") != 1:
        raise ValueError("expected exactly one httpServices section")

    newline = "\r\n" if "\r\n" in source else "\n"
    block = newline.join(
        [
            f'\t\t<service name="{SERVICE_NAME}"',
            f'\t\t\t\trootUrl="{ROOT_URL}"',
            '\t\t\t\tenable="true"',
            '\t\t\t\treuseSessions="autouse"',
            '\t\t\t\tsessionMaxAge="20"',
            '\t\t\t\tpoolSize="10"',
            '\t\t\t\tpoolTimeout="5">',
            "\t\t\t<accessTokenAuthentication>",
            "\t\t\t\t<issuers/>",
            "\t\t\t\t<accessTokenRecepientName/>",
            "\t\t\t</accessTokenAuthentication>",
            "\t\t</service>",
        ]
    )
    marker = "\t</httpServices>"
    if marker not in source:
        raise ValueError("httpServices closing tag has an unexpected indentation")
    return source.replace(marker, block + newline + marker, 1), True


def configure(path: Path, backup: Path, apply: bool) -> bool:
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    source = raw.decode("utf-8-sig")
    rendered, changed = render_vrd(source)
    if not changed:
        print(f"already configured: {path}")
        return False
    if not apply:
        print(f"would add {SERVICE_NAME} ({ROOT_URL}) to {path}")
        print(f"would create backup: {backup}")
        return True
    if backup.exists():
        raise FileExistsError(f"backup already exists: {backup}")

    original_stat = path.stat()
    shutil.copy2(path, backup)
    payload = (b"\xef\xbb\xbf" if has_bom else b"") + rendered.encode("utf-8")
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix=f".{path.name}.", dir=path.parent, delete=False) as temporary:
            temporary.write(payload)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_name = temporary.name
        os.chmod(temporary_name, original_stat.st_mode)
        os.chown(temporary_name, original_stat.st_uid, original_stat.st_gid)
        os.replace(temporary_name, path)
        temporary_name = None
    finally:
        if temporary_name is not None:
            Path(temporary_name).unlink(missing_ok=True)
    print(f"configured: {path}")
    print(f"backup: {backup}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--backup", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    configure(args.path, args.backup, args.apply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
