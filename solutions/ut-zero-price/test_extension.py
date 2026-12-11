import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXTENSION = ROOT / "solutions" / "ut-zero-price" / "extension"
MODULE = EXTENSION / "CommonModules" / "ПродажиСервер" / "Ext" / "Module.bsl"


class UtZeroPriceExtensionTests(unittest.TestCase):
    def test_extension_is_patch_for_ut_compatibility_mode(self):
        configuration = (EXTENSION / "Configuration.xml").read_text(encoding="utf-8-sig")
        self.assertIn(
            "<ConfigurationExtensionPurpose>Patch</ConfigurationExtensionPurpose>",
            configuration,
        )
        self.assertIn(
            "<ConfigurationExtensionCompatibilityMode>Version8_3_27</ConfigurationExtensionCompatibilityMode>",
            configuration,
        )

    def test_only_rtui_price_control_is_removed(self):
        module = MODULE.read_text(encoding="utf-8-sig")
        rtui_start = module.index(
            'ИначеЕсли ИмяТаблицы = "Документ.РеализацияТоваровУслуг" Тогда'
        )
        next_branch = module.index("\n\tИначеЕсли ", rtui_start + 1)
        rtui_branch = module[rtui_start:next_branch]

        removed_check = (
            '#Удаление\n'
            '\t\tМассивПроверок.Добавить("КонтрольЗаполненияЦен");\n'
            '#КонецУдаления'
        )
        self.assertIn(removed_check, rtui_branch)
        self.assertEqual(module.count("#Удаление"), 1)
        self.assertEqual(module.count("#КонецУдаления"), 1)

    def test_other_rtui_checks_remain_enabled(self):
        module = MODULE.read_text(encoding="utf-8-sig")
        rtui_start = module.index(
            'ИначеЕсли ИмяТаблицы = "Документ.РеализацияТоваровУслуг" Тогда'
        )
        next_branch = module.index("\n\tИначеЕсли ", rtui_start + 1)
        rtui_branch = module[rtui_start:next_branch]

        for check in (
            "КорректностьЗаполненияСклада",
            "КорректностьВыбораНоменклатурыПоНалогообложениюНДС",
            "КорректностьСуммыИСуммыНДС",
            "КорректностьСуммыНДС",
        ):
            self.assertIn(check, rtui_branch)


if __name__ == "__main__":
    unittest.main()
