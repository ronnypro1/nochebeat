import ast
import re
import unittest
from pathlib import Path

from nochebeat import i18n

ROOT = Path(__file__).resolve().parent.parent / "nochebeat"


def marked_texts():
    """Todos los textos literales que se pasan a tr() o N_() en el código."""
    found = {}
    for file in ROOT.rglob("*.py"):
        if file.name == "i18n.py":
            continue
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in ("tr", "N_") and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                found.setdefault(node.args[0].value, []).append(file.name)
    return found


class I18nTest(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("es")

    def test_every_marked_text_has_english(self):
        missing = sorted(t for t in marked_texts() if t not in i18n.EN)
        self.assertEqual(missing, [])

    def test_no_unused_translations(self):
        used = set(marked_texts())
        # estas se eligen con un if dentro de tr(): se revisan aparte
        unused = sorted(t for t in i18n.EN if t not in used)
        self.assertEqual(unused, [])

    def test_placeholders_match(self):
        for spanish, english in i18n.EN.items():
            self.assertEqual(sorted(re.findall(r"{\w+}", spanish)),
                             sorted(re.findall(r"{\w+}", english)), spanish)

    def test_languages(self):
        i18n.set_language("en")
        self.assertEqual(i18n.tr("Ajustes"), "Settings")
        self.assertEqual(i18n.tr("Texto que no existe"), "Texto que no existe")
        self.assertEqual(i18n.tr("Se pausará en {minutes} min", minutes=5),
                         "It will pause in 5 min")
        i18n.set_language("es")
        self.assertEqual(i18n.tr("Ajustes"), "Ajustes")
        self.assertEqual(i18n.tr("Se pausará en {minutes} min", minutes=5),
                         "Se pausará en 5 min")

    def test_auto_follows_system(self):
        import os
        old = {k: os.environ.get(k) for k in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG")}
        try:
            for key in old:
                os.environ.pop(key, None)
            os.environ["LC_ALL"] = "es_EC.UTF-8"
            self.assertEqual(i18n.resolve("auto"), "es")
            os.environ["LC_ALL"] = "en_US.UTF-8"
            self.assertEqual(i18n.resolve("auto"), "en")
            os.environ["LC_ALL"] = "de_DE.UTF-8"
            self.assertEqual(i18n.resolve("auto"), "en")
            self.assertEqual(i18n.resolve("es"), "es")
        finally:
            for key, value in old.items():
                os.environ.pop(key, None)
                if value is not None:
                    os.environ[key] = value


if __name__ == "__main__":
    unittest.main()
