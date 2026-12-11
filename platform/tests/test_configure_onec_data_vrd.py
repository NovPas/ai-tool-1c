from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "configure_onec_data_vrd", ROOT / "platform/cli/configure_onec_data_vrd.py"
)
assert SPEC and SPEC.loader
VRD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VRD)


class ConfigureOnecDataVrdTests(unittest.TestCase):
    SOURCE = (
        '<?xml version="1.0" encoding="UTF-8"?>\r\n'
        '<point xmlns="http://v8.1c.ru/8.2/virtual-resource-system">\r\n'
        '\t<httpServices>\r\n'
        '\t\t<service name="ai"\r\n'
        '\t\t\t\trootUrl="ai"\r\n'
        '\t\t\t\tenable="true">\r\n'
        '\t\t</service>\r\n'
        '\t</httpServices>\r\n'
        '</point>\r\n'
    )

    def test_adds_only_requested_service_and_preserves_crlf(self) -> None:
        rendered, changed = VRD.render_vrd(self.SOURCE)
        self.assertTrue(changed)
        self.assertIn('name="AIСервисДанных"', rendered)
        self.assertIn('rootUrl="objects"', rendered)
        self.assertEqual(1, rendered.count('name="ai"'))
        self.assertNotIn("\n", rendered.replace("\r\n", ""))

    def test_is_idempotent(self) -> None:
        rendered, _ = VRD.render_vrd(self.SOURCE)
        repeated, changed = VRD.render_vrd(rendered)
        self.assertFalse(changed)
        self.assertEqual(rendered, repeated)

    def test_rejects_root_url_conflict(self) -> None:
        source = self.SOURCE.replace('rootUrl="ai"', 'rootUrl="objects"')
        with self.assertRaisesRegex(ValueError, "already used"):
            VRD.render_vrd(source)

    def test_apply_creates_backup_and_preserves_bom(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "default.vrd"
            backup = Path(directory) / "default.vrd.bak"
            path.write_bytes(b"\xef\xbb\xbf" + self.SOURCE.encode("utf-8"))
            self.assertTrue(VRD.configure(path, backup, True))
            self.assertEqual(b"\xef\xbb\xbf", path.read_bytes()[:3])
            self.assertEqual(b"\xef\xbb\xbf" + self.SOURCE.encode("utf-8"), backup.read_bytes())


if __name__ == "__main__":
    unittest.main()
