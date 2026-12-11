#!/usr/bin/env python3
"""Prepare a Vanessa Automation batch run; execution requires --apply."""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_EPF = "4173a2a2b3690d05a2261015e09bc7837b0904cf1493ce2c28c56431e8dfb9fa"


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


def test_client_profile(config: dict[str, Any], work: dict[str, Any]) -> dict[str, Any]:
    """Build a batch profile with the same stable name used by MCP mode."""
    profile_name = config.get("profile", work["id"])
    return {
        "Имя": profile_name,
        "Синоним": profile_name,
        "ТипКлиента": "Тонкий",
        "ПутьКИнфобазе": (f'File="{work["path"]}";' if work.get("type") == "file"
                              else f'Srvr="{work["server"]}";Ref="{work["ref"]}";'),
        "ПортЗапускаТестКлиента": config["batchPort"],
        "ИмяКомпьютера": "localhost",
        "ДопПараметры": f'/N"{work.get("user", "")}" /Lru /VLru',
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature", type=Path)
    parser.add_argument(
        "--database",
        help="Target database id/name/alias (defaults to .v8-project.json default)",
    )
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        registry = load(ROOT / ".v8-project.json")
        config = load(ROOT / "platform/vanessa/vanessa.json")
        work = database(registry, args.database or registry["default"])
        manager = database(registry, registry["vanessaManager"])
        client = Path(work.get("v8path", registry["v8path"])) / "1cv8c"
        epf = ROOT / config["epf"]
        feature = args.feature.resolve(strict=True)
        required = [client, epf]
        for item in (work, manager):
            if item.get("type") == "file":
                required.append(Path(item["path"]) / "1Cv8.1CD")
        missing = [str(path) for path in required if not path.is_file()]
        if missing:
            raise RuntimeError("Required files are missing: " + ", ".join(missing))
        if hashlib.sha256(epf.read_bytes()).hexdigest() != EXPECTED_EPF:
            raise RuntimeError("Pinned Vanessa EPF checksum does not match")
        stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
        report = ROOT / "runtime/reports" / f"vanessa-{stamp}"
        params = {
            "КаталогФич": str(feature), "ВыполнитьСценарии": True,
            "ЗавершитьРаботуСистемы": True, "ЗакрытьTestClientПослеЗапускаСценариев": True,
            "ДелатьОтчетВФорматеjUnit": True, "КаталогВыгрузкиJUnit": str(report),
            "ВыгружатьСтатусВыполненияСценариевВФайл": True,
            "ПутьКФайлуДляВыгрузкиСтатусаВыполненияСценариев": str(report / "status.txt"),
            "ДелатьЛогВыполненияСценариевВТекстовыйФайл": True,
            "ИмяФайлаЛогВыполненияСценариев": str(report / "steps.log"),
            "ДиапазонПортовTestclient": f'{config["batchPort"]}-{config["batchPort"] + 49}',
            "ДанныеКлиентовТестирования": [test_client_profile(config, work)],
        }
        params_path = report / "VAParams.json"
        command = [str(client), "ENTERPRISE", *connection(manager), *authentication(manager),
                   "/Lru", "/VLru", "/DisableStartupDialogs", "/DisableStartupMessages", "/TESTMANAGER",
                   "/Execute", str(epf), "/C",
                   f"StartFeaturePlayer;QuietInstallVanessaExt;DisableFirstRunHelper;VAParams={params_path}",
                   "/Out", str(report / "manager.log")]
        print(json.dumps({"report": str(report), "command": command, "params": params},
                         ensure_ascii=False, indent=2))
        if not args.apply:
            print("Prepared only; no directory was created and no 1C process was started.")
            return 0
        report.mkdir(parents=True)
        params_path.write_text(json.dumps(params, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (report / "command.json").write_text(json.dumps(command, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        return subprocess.run(command, check=False).returncode
    except (FileNotFoundError, KeyError, RuntimeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
