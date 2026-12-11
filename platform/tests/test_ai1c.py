from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("ai1c", ROOT / "platform/cli/ai1c.py")
assert SPEC and SPEC.loader
AI1C = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AI1C)


class Ai1cTests(unittest.TestCase):
    def test_resolve_database_by_id_alias_and_name(self) -> None:
        registry = {"default": "main", "databases": [
            {"id": "main", "name": "Основная", "aliases": ["prod"]}
        ]}
        for identity in (None, "main", "Основная", "prod"):
            self.assertEqual("main", AI1C.resolve_database(registry, identity)["id"])

    def test_resolve_unknown_database(self) -> None:
        with self.assertRaisesRegex(ValueError, "database not found"):
            AI1C.resolve_database({"default": "missing", "databases": []}, None)

    def test_manifest_detects_hash_and_extra_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            payload = base / "payload.txt"
            payload.write_text("expected", encoding="utf-8")
            manifest = base / "manifest.json"
            manifest.write_text(json.dumps({"files": [{
                "path": "payload.txt", "size": payload.stat().st_size,
                "sha256": AI1C.sha256(payload)
            }]}), encoding="utf-8")
            self.assertEqual([], AI1C.verify_manifest(manifest))
            payload.write_text("changed!", encoding="utf-8")
            self.assertTrue(any("hash mismatch" in item for item in AI1C.verify_manifest(manifest)))
            (base / "extra.txt").write_text("extra", encoding="utf-8")
            self.assertTrue(any("untracked vendor file" in item for item in AI1C.verify_manifest(manifest)))

    def test_platform_override(self) -> None:
        registry = {"v8path": "/default"}
        self.assertEqual(Path("/override"), AI1C.platform_path(registry, {"v8path": "/override"}))


if __name__ == "__main__":
    unittest.main()
