"""The legal documents: complete in both languages, shipped inside the app, and shown in Settings.

Run with:  python3 -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import _isolated  # noqa: E402,F401 - first: a throw-away HOME

from linuxricer.core import legal  # noqa: E402
import sync_legal  # noqa: E402


class TestLegalDocs(unittest.TestCase):
    def test_app_copies_match_the_repository(self):
        # tools/sync_legal.py copies these; a stale copy would show users an old policy
        for src in sync_legal.sources():
            with self.subTest(src.name):
                dest = sync_legal.DEST / src.name
                self.assertTrue(dest.is_file(), f"{dest} missing: run tools/sync_legal.py")
                self.assertEqual(src.read_bytes(), dest.read_bytes(), f"{dest} is stale: run tools/sync_legal.py")

    def test_every_document_in_both_languages(self):
        for doc in legal.DOCS:
            en, it = legal.doc_text(doc, "en"), legal.doc_text(doc, "it")
            with self.subTest(doc):
                self.assertTrue(en.strip() and it.strip())
                self.assertNotEqual(en, it)

    def test_privacy_policy_has_the_gdpr_essentials(self):
        en, it = legal.doc_text("privacy", "en"), legal.doc_text("privacy", "it")
        for text in (en, it):
            for needle in ("Garante", "77", "15", "6, par. 1, lett. f" if text is it else "6(1)(f)",
                           "github.com/HexRelic/LinuxRicer"):
                self.assertIn(needle, text)

    def test_terms_keep_the_mandatory_protections(self):
        for lang in ("en", "it"):
            text = legal.doc_text("terms", lang)
            for needle in ("1229", "33", "66-bis", "593/2008", "GPL"):
                self.assertIn(needle, text)

    def test_license_is_the_gpl(self):
        text = legal.license_text()
        self.assertIn("GNU GENERAL PUBLIC LICENSE", text)
        self.assertIn("Version 3, 29 June 2007", text)
        self.assertIn("HexRelic", text)

    def test_credits_list_and_ship_licence_texts(self):
        self.assertIn("JetBrains Mono", legal.credits_text())
        files = legal.credit_license_files()
        labels = "\n".join(label for label, _t in files)
        self.assertIn("OFL.txt", labels)
        self.assertTrue(any("MIT" in t or "Permission is hereby granted" in t for _l, t in files))
        self.assertEqual(len({t for _l, t in files}), len(files))  # identical texts shown once


class TestCredits(unittest.TestCase):
    OWN_PALETTES = ("Wildstyle", "Starfield", "CyberNetrunner", "Graphite", "Fumetti", "Saturday Morning", "Saturday Night", "Tasogare", "Shadow Theatre", "Shadow Matinee", "New Year")

    def test_every_builtin_palette_is_ours_or_credited(self):
        import third_party_licenses as tpl
        from linuxricer.core.schemes import BUILTIN
        credited = " ".join(row[0] for row in tpl.PALETTE_CREDITS)
        for p in BUILTIN:
            with self.subTest(p.name):
                family = p.name.split()[0]
                self.assertTrue(p.name.startswith(self.OWN_PALETTES) or family in credited,
                                f"{p.name}: add its scheme to PALETTE_CREDITS in tools/third_party_licenses.py")

    def test_credits_file_is_current(self):
        import third_party_licenses as tpl
        text = (ROOT / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
        for row in tpl.PALETTE_CREDITS + tpl.DESIGN_CREDITS:
            self.assertIn(row[1], text, "run tools/third_party_licenses.py")
        self.assertIn("omerxx", text)
        self.assertIn("Kovid Goyal", text)

    def test_no_product_names_as_theme_names(self):
        from linuxricer.core import obsidian_themes as O
        names = " ".join(O.index())
        self.assertNotIn("2077", names)
        self.assertIn("Cyberpunk", O.index())
        # a rice saved before the rename still finds its theme
        self.assertEqual(O.theme_dir("Cyberpunk 2077"), O.theme_dir("Cyberpunk"))
        self.assertIsNotNone(O.theme_dir("Cyberpunk"))


class TestMarkdownBlocks(unittest.TestCase):
    def test_index_and_language_link_are_dropped(self):
        md = ("# Title\n\nAbout it. [Versione italiana](X.it.md).\n\n- 🟢 [In short](#in-short)\n"
              "- 🧑 [Who](#who)\n\n## In short\n\n- a **bold** point\n")
        kinds = [k for k, _s in legal.blocks(md)]
        self.assertEqual(kinds, ["h1", "p", "h2", "li"])
        p = "".join(t for t, _s in legal.blocks(md)[1][1])
        self.assertEqual(p, "About it.")
        self.assertIn(("bold", "b"), legal.blocks(md)[3][1])

    def test_links_keep_text_and_web_address(self):
        s = "".join(t for t, _st in legal.spans(
            "see [the policy](https://example.org/p), [LICENSE](../../LICENSE) and [me](mailto:a@b.c)"))
        self.assertEqual(s, "see the policy (https://example.org/p), LICENSE and me")

    def test_tables_become_rows(self):
        md = "| | |\n|---|---|\n| Project | `x` |\n"
        b = legal.blocks(md)
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0][0], "row")
        self.assertIn(("x", "code"), b[0][1])

    def test_every_shipped_document_parses(self):
        for doc in legal.DOCS:
            for lang, _name in legal.LANGS:
                b = legal.blocks(legal.doc_text(doc, lang))
                self.assertGreater(len(b), 10)
                self.assertEqual(b[0][0], "h1")


if __name__ == "__main__":
    unittest.main()
