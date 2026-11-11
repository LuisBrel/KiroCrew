"""CalDAV XML handling: iCloud sometimes wraps calendar-data in CDATA.

A CDATA-wrapped resource used to fail every write path (cancel/restore/update)
with caldav_component_not_found while reads still worked, because the wrapper
survived parsing and the first line was `<![CDATA[BEGIN:VCALENDAR`.
"""

from __future__ import annotations

import importlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "apple" / "scripts"


def load():
    saved = {n: sys.modules.pop(n) for n in ("apple_lib", "caldav_lib") if n in sys.modules}
    sys.path.insert(0, str(SCRIPTS))
    try:
        return {n: importlib.import_module(n) for n in ("apple_lib", "caldav_lib")}
    finally:
        sys.path.remove(str(SCRIPTS))
        for n in ("apple_lib", "caldav_lib"):
            sys.modules.pop(n, None)
        sys.modules.update(saved)


C = load()["caldav_lib"]


class CdataTests(unittest.TestCase):
    def test_a_cdata_wrapped_calendar_is_unwrapped(self) -> None:
        text = C._xml_unescape("<![CDATA[BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nEND:VCALENDAR\r\n]]>")
        self.assertTrue(text.strip().startswith("BEGIN:VCALENDAR"))
        self.assertTrue(text.strip().endswith("END:VCALENDAR"))

    def test_entities_inside_cdata_are_literal(self) -> None:
        self.assertEqual(C._xml_unescape("<![CDATA[A &amp; B]]>"), "A &amp; B")

    def test_plain_xml_text_still_decodes_entities(self) -> None:
        self.assertEqual(C._xml_unescape("A &amp; B &lt;x&gt;"), "A & B <x>")

    def test_text_of_extracts_a_cdata_calendar_data_node(self) -> None:
        block = ('<C:response><D:href>/cal/x.ics</D:href><D:propstat><D:prop>'
                 '<D:getetag>"e1"</D:getetag><C:calendar-data><![CDATA[BEGIN:VCALENDAR\r\n'
                 'BEGIN:VEVENT\r\nUID:x\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n]]></C:calendar-data>'
                 '</D:prop></D:propstat></C:response>')
        ics = C._text_of(block, "calendar-data")
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR"))

    def test_splice_finds_the_component_in_an_unwrapped_resource(self) -> None:
        raw = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:x\r\n"
               "SUMMARY:a\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
        parsed = C.parse_components(raw)
        lines = [line for line in parsed[0]["lines"]]
        out = C._splice(raw, 0, lines)
        self.assertIn("VERSION:2.0", out)
        self.assertTrue(out.strip().endswith("END:VCALENDAR"))


if __name__ == "__main__":
    unittest.main()
