from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


def load_tool(name: str):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "platform" / "vanessa" / f"{name}.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


INTERACTIVE = load_tool("vanessa_interactive")
BATCH = load_tool("vanessa_run")
MCP_SMOKE = load_tool("mcp_smoke")


class VanessaCommandTests(unittest.TestCase):
    def test_empty_user_is_omitted(self) -> None:
        self.assertEqual([], INTERACTIVE.authentication({"user": ""}))
        self.assertEqual([], BATCH.authentication({}))

    def test_named_user_is_passed(self) -> None:
        expected = ["/N", "Администратор"]
        self.assertEqual(expected, INTERACTIVE.authentication({"user": "Администратор"}))
        self.assertEqual(expected, BATCH.authentication({"user": "Администратор"}))

    def test_sse_json(self) -> None:
        payload = MCP_SMOKE.sse_json('event: message\ndata: {"jsonrpc":"2.0","id":1}\n\n')
        self.assertEqual(1, payload["id"])

    def test_batch_uses_stable_profile_name(self) -> None:
        profile = BATCH.test_client_profile(
            {"profile": "AI Tool 1C", "batchPort": 48250},
            {"id": "retail_demo", "type": "file", "path": "/tmp/demo", "user": "Admin"},
        )
        self.assertEqual("AI Tool 1C", profile["Имя"])
        self.assertEqual("AI Tool 1C", profile["Синоним"])

    def test_batch_can_resolve_explicit_target_database(self) -> None:
        registry = {
            "databases": [
                {"id": "retail_demo", "name": "Розница demo"},
                {"id": "ut_demo", "name": "Управление торговлей demo"},
            ]
        }
        self.assertEqual(
            "ut_demo",
            BATCH.database(registry, "ut_demo")["id"],
        )


if __name__ == "__main__":
    unittest.main()
