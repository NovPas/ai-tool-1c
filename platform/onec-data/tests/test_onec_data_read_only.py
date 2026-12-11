from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[3]
EXTENSION = ROOT / "platform/onec-data/extension"
MCP = ROOT / "platform/onec-data/mcp"

EXPECTED_TOOLS = {
    "find_types",
    "describe_type",
    "find_objects",
    "read_object",
    "describe_register",
    "read_register_slice",
    "read_register_history",
}


class OnecDataReadOnlyTests(unittest.TestCase):
    def test_extension_compatibility_matches_retail_demo(self) -> None:
        extension = (EXTENSION / "Configuration.xml").read_text(encoding="utf-8-sig")
        configuration = (ROOT / "runtime/work/configuration/Configuration.xml").read_text(
            encoding="utf-8-sig"
        )
        extension_mode = re.search(
            r"<ConfigurationExtensionCompatibilityMode>([^<]+)</ConfigurationExtensionCompatibilityMode>",
            extension,
        )
        configuration_mode = re.search(r"<CompatibilityMode>([^<]+)</CompatibilityMode>", configuration)
        self.assertIsNotNone(extension_mode)
        self.assertIsNotNone(configuration_mode)
        self.assertEqual(configuration_mode.group(1), extension_mode.group(1))

    def test_http_service_exposes_exactly_seven_get_handlers(self) -> None:
        service = EXTENSION / "HTTPServices/AIСервисДанных.xml"
        root = ET.parse(service).getroot()
        namespace = {"md": "http://v8.1c.ru/8.3/MDClasses"}
        methods = root.findall(".//md:Method", namespace)
        self.assertEqual(7, len(methods))
        self.assertEqual(
            {"GET"},
            {method.findtext("md:Properties/md:HTTPMethod", namespaces=namespace) for method in methods},
        )
        self.assertEqual(
            {
                "НайтиТипы",
                "ОписатьТип",
                "НайтиОбъекты",
                "ПрочитатьОбъект",
                "ОписатьРегистр",
                "ПолучитьСрезРегистра",
                "ПолучитьИсториюРегистра",
            },
            {method.findtext("md:Properties/md:Handler", namespaces=namespace) for method in methods},
        )

    def test_extension_contains_no_mutation_primitives(self) -> None:
        source = "\n".join(path.read_text(encoding="utf-8-sig") for path in EXTENSION.rglob("*.bsl"))
        forbidden = {
            "transaction": r"НачатьТранзакцию|ЗафиксироватьТранзакцию|ОтменитьТранзакцию",
            "object write": r"\.Записать\s*\(",
            "object creation": r"СоздатьЭлемент\s*\(|СоздатьДокумент\s*\(",
            "register write": r"СоздатьНаборЗаписей\s*\(",
            "write permission": r'ПравоДоступа\s*\(\s*"(?:Добавление|Изменение|Удаление)"',
            "write handlers": r"СоздатьОбъект|ЗаписатьЗначениеРегистра",
            "write contract": r"createTemplate|recordTemplate|operations\.record",
        }
        for label, pattern in forbidden.items():
            with self.subTest(label=label):
                self.assertIsNone(re.search(pattern, source, re.IGNORECASE), label)

    def test_mcp_source_exposes_only_expected_read_tools(self) -> None:
        copy = (MCP / "src/copy.ts").read_text(encoding="utf-8")
        server = (MCP / "src/server.ts").read_text(encoding="utf-8")
        execute = (MCP / "src/execute.ts").read_text(encoding="utf-8")
        names = set(re.findall(r'^\s{2}([a-z_]+):\s*"', copy, re.MULTILINE))
        self.assertTrue(EXPECTED_TOOLS.issubset(names))
        self.assertNotRegex(copy + server + execute, r"create_object|write_register_record")
        self.assertNotRegex(execute, r'method:\s*"(?:POST|PUT|PATCH|DELETE)"')
        self.assertIn("readOnlyHint: true", copy)
        self.assertIn("destructiveHint: false", copy)

    def test_compiled_mcp_runtime_lists_seven_read_only_tools(self) -> None:
        script = r'''
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { createMcpServer } from "./dist/server.js";
const service = { async request() { return { text: "{}" }; } };
const server = createMcpServer(service);
const [serverSide, clientSide] = InMemoryTransport.createLinkedPair();
const client = new Client({ name: "read-only-contract", version: "1.0.0" });
await Promise.all([server.connect(serverSide), client.connect(clientSide)]);
const result = await client.listTools();
process.stdout.write(JSON.stringify(result.tools.map(({name, annotations}) => ({name, annotations}))));
await client.close();
await server.close();
'''
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=MCP,
            text=True,
            capture_output=True,
            check=True,
        )
        tools = json.loads(completed.stdout)
        self.assertEqual(EXPECTED_TOOLS, {tool["name"] for tool in tools})
        for tool in tools:
            self.assertEqual(
                {
                    "readOnlyHint": True,
                    "destructiveHint": False,
                    "idempotentHint": True,
                    "openWorldHint": True,
                },
                tool["annotations"],
                tool["name"],
            )

    def test_live_smoke_script_has_valid_javascript(self) -> None:
        subprocess.run(
            ["node", "--check", str(ROOT / "platform/onec-data/scripts/onec_data_smoke.mjs")],
            text=True,
            capture_output=True,
            check=True,
        )


if __name__ == "__main__":
    unittest.main()
