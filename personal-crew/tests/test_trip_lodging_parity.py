"""The lodging reference, the engine and the price card must name the same kinds.

`references/lodging.md` is what an agent reads before it prices anywhere to sleep, and
`stay.py` is what can actually be compared. They drifted once: the reference sold an
Airbnb-style private room as one of the products while the engine refused that kind
outright, so "compare a private room against a hotel room" had nowhere to go. Both
sides are parsed and compared here, the same way `test_trip_skill_cli_parity.py`
compares the router against the CLI.
"""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
LODGING = APP / "skills" / "trip-planner" / "references" / "lodging.md"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import pricecards, stay  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"
# A backticked single word is a kind code; a path or a command contains a slash, a dot
# or an underscore, and this pattern does not match those.
CODE = re.compile(r"`([a-z][a-z&-]*)`")
# The card is addressed to the user: `owner-read` is the one backticked word in it
# that is not a kind of stay.
NOT_A_KIND = {"owner-read"}


def kinds_section() -> str:
    text = LODGING.read_text(encoding="utf-8")
    start = text.index("## The kinds of stay")
    rest = text[start + 1:]
    end = rest.find("\n## ")
    return rest if end == -1 else rest[:end]


def kinds_the_reference_names() -> set[str]:
    return set(CODE.findall(kinds_section()))


class LodgingReferenceTests(unittest.TestCase):
    def test_every_kind_the_engine_prices_is_named_with_its_code(self) -> None:
        missing = set(stay.KINDS) - kinds_the_reference_names()
        self.assertEqual(missing, set(),
                         f"the engine can price {sorted(missing)} and the reference never says so")

    def test_the_reference_names_no_kind_the_engine_cannot_price(self) -> None:
        unknown = kinds_the_reference_names() - set(stay.KINDS)
        self.assertEqual(unknown, set(),
                         f"the reference offers {sorted(unknown)} and the engine refuses that kind")

    def test_it_still_says_which_kinds_start_shared(self) -> None:
        text = kinds_section()
        for kind in stay.SHARED_ROOM_KINDS:
            self.assertIn(f"`{kind}`", text, f"{kind} starts shared and the reference does not say it")


class PriceCardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        from tripdesk import workspace

        data = workspace.load(SLUG)
        self.text = pricecards.build(SLUG, data["request"], data["skeleton"], data["plan"], data["options"])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_the_lodging_card_asks_for_every_kind(self) -> None:
        missing = set(stay.KINDS) - set(CODE.findall(self.text))
        self.assertEqual(missing, set(),
                         f"the card does not ask the user to price {sorted(missing)}")

    def test_the_card_names_no_backticked_word_that_is_not_a_kind(self) -> None:
        stray = set(CODE.findall(self.text)) - set(stay.KINDS) - NOT_A_KIND
        self.assertEqual(stray, set(),
                         f"the card names {sorted(stray)}, which is neither a kind nor known")


if __name__ == "__main__":
    unittest.main(verbosity=2)
