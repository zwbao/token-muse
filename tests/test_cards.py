"""Exercise native portrait layouts, including the full leap-year grid."""

import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from muse.cards import CARD_NAMES, TANGERINE, day_grid, render_card  # noqa: E402
from muse.pricing import quote  # noqa: E402
from muse.repo_qr import MODULES  # noqa: E402
from muse.report import Report, demo  # noqa: E402


class Portraits(unittest.TestCase):
    def test_no_duplicate_or_missing_days_between_halves(self):
        for year in (2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030):
            with self.subTest(year=year):
                r = Report(year, "UTC", f"{year + 1}-01-01")
                r.add(date(year, 6, 30), "A", 1, 2, 3)
                r.add(date(year, 7, 1), "A", 2, 3, 4)
                r.traces.add(date(year, 7, 2))
                canvas = Mock()
                day_grid(canvas, r.finish())
                cells = [call.args for call in canvas.box.call_args_list if call.args[0][1] < 590]
                self.assertEqual(len(cells), r.days)
                self.assertEqual(len({tuple(x[0]) for x in cells}), r.days)
                self.assertEqual(sum(row[1] == TANGERINE for row in cells), 1)
                self.assertEqual(sum(row[1] == "#ECF1F8" for row in cells), 1)
                self.assertEqual(sum(row[1] == "#E6ECF4" for row in cells), r.gaps)
                self.assertTrue(all(74 <= rect[0] and rect[2] <= 681 for rect, *_ in cells))
                peak = next(row for row in cells if row[1] == TANGERINE)
                self.assertGreaterEqual(peak[0][1], 459)

    def test_qr_at_integer_scale_with_quiet_zone(self):
        r = demo()
        for s in (1, 2, 3):
            im = render_card(3, r, "", s, "model", quote(r.versions))
            self.assertEqual(im.size, (720 * s, 960 * s))
            for y in range(37):
                for x in range(37):
                    px = im.getpixel(((506 + 4 * x + 2) * s, (716 + 4 * y + 2) * s))
                    dark = 4 <= x < 33 and 4 <= y < 33 and MODULES[y - 4][x - 4] == "1"
                    self.assertEqual(px, (23, 38, 64) if dark else (255, 255, 255))

    def test_independent_layouts_for_small_or_large_rosters(self):
        for models, mode in [
            (["private-deployment"], "model"),
            (["gpt-5.4", "deepseek-flash"], "model"),
            (["claude-opus-4-6", "claude-opus-4-5", "claude-sonnet-4-5"], "model"),
            (["claude-opus-4-6", "claude-opus-4-5"], "family"),
        ]:
            r = Report(2024, "UTC", "2025-01-01")
            for i, m in enumerate(models):
                r.add("2024-02-29", "Local", 10**18 if i else 8, 0, 0, m)
            before = r.snapshot()
            for page in (0, 1):
                card = render_card(page, r, "云" * 32, 1, mode, quote(r.versions))
                self.assertEqual(card.size, (720, 960))
                self.assertFalse(card.info)
            self.assertEqual(before, r.snapshot())

    def test_public_previews(self):
        self.assertEqual(len(set(CARD_NAMES)), 4)
        for name in ("cover", "lineup", "calendar", "cost"):
            with Image.open(ROOT / "references" / "cards" / f"{name}.png") as im:
                self.assertEqual(im.size, (720, 960))
                self.assertFalse(im.info)
                im.verify()
