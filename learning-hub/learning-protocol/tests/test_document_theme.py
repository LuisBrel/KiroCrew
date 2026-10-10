from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from docx import Document

from tools.gen_utils import BLUE, FONT_BODY, PEARL, add_table_with_header, style_document
from tools.german_grammar_curriculum import DOMAIN_LESSONS


ROOT = Path(__file__).resolve().parents[1]


class DocumentThemeTests(unittest.TestCase):
    def test_shared_theme_is_aptos_orange_and_pearl(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "theme.docx"
            doc = Document()
            style_document(doc, "Theme test", "Readable output")
            add_table_with_header(doc, ["Key", "Value"], [["Font", FONT_BODY]], auto_math=False)
            doc.save(path)
            with zipfile.ZipFile(path) as archive:
                xml = (archive.read("word/document.xml") + archive.read("word/styles.xml")).decode("utf-8")
            self.assertIn("Aptos", xml)
            self.assertIn(BLUE, xml)
            self.assertIn(PEARL, xml)
            self.assertNotIn("Calibri", xml)

    def test_german_curriculum_matches_every_inventory_domain(self):
        inventory = json.loads((ROOT / "knowledge/german-a1-b2/grammar-inventory.json").read_text(encoding="utf-8"))
        for level in ("A1", "A2", "B1", "B2"):
            self.assertEqual(inventory["levels"][level], [item["domain"] for item in DOMAIN_LESSONS[level]])
            for item in DOMAIN_LESSONS[level]:
                self.assertTrue(item["source_sections"])
                self.assertTrue(item["explanation"])
                self.assertGreaterEqual(len(item["patterns"]), 3)
                self.assertGreaterEqual(len(item["examples"]), 3)
                self.assertTrue(item["common_error"])


if __name__ == "__main__":
    unittest.main()
