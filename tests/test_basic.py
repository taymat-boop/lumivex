"""Pruebas minimas, sin hardware ni ventana: python -m unittest discover -s tests"""
import os, sys, json, glob, tempfile, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import core, core_zones, devices, i18n, i18n_en


class Config(unittest.TestCase):
    def test_default_when_missing(self):
        old = core.CONFIG_PATH
        core.CONFIG_PATH = os.path.join(tempfile.mkdtemp(), "nope.json")
        try:
            c = core.load_config()
            self.assertIn(c["active"], c["profiles"])
            self.assertTrue(c["settings"].get("tray", False))
        finally: core.CONFIG_PATH = old

    def test_roundtrip(self):
        old = core.CONFIG_PATH
        core.CONFIG_PATH = os.path.join(tempfile.mkdtemp(), "c.json")
        try:
            c = core.load_config(); core.save_config(c)
            self.assertEqual(core.load_config()["active"], c["active"])
        finally: core.CONFIG_PATH = old


class Effects(unittest.TestCase):
    def test_every_effect_renders(self):
        for key in core.EFFECTS:
            p = core.default_profile(); p["base"]["type"] = key
            r = core.Renderer(poll=False)
            cols = r.frame(1.0, core.normalize_profile(p), None)
            self.assertTrue(cols, key)
            for c in list(cols.values())[:20]: self.assertEqual(len(c), 3)

    def test_zone_modes_have_names(self):
        for m in core_zones.MODES: self.assertTrue(core_zones.MODES[m])


class DeviceProfiles(unittest.TestCase):
    def test_profiles_are_valid_json_with_required_keys(self):
        files = glob.glob(os.path.join(HERE, "devices", "*.json"))
        self.assertTrue(files)
        for f in files:
            with open(f, encoding="utf-8") as fh: d = json.load(fh)
            self.assertIn("name", d, f); self.assertIn("keyboard", d, f)


class Translations(unittest.TestCase):
    def test_no_empty_translation(self):
        for k, v in i18n_en.EN.items(): self.assertTrue(v.strip(), k)

    def test_tr_passthrough_and_english(self):
        i18n.set_lang("es"); self.assertEqual(i18n.tr("INICIO"), "INICIO")
        i18n.set_lang("en"); self.assertEqual(i18n.tr("INICIO"), "HOME")
        i18n.set_lang("auto")


class ModulesImport(unittest.TestCase):
    def test_import_non_gui_modules(self):
        for m in ("brand", "devices", "fxhid", "kbhid", "tray", "core_geo"): __import__(m)


if __name__ == "__main__":
    unittest.main()
