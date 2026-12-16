"""Synthetic unit tests. None of these tests use the operator's home directory."""

import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from muse.honors import title
from muse.poster import ART, caption, cast, validate_handle
from muse.pricing import OTHER, book, canonical, quote
from muse.report import Report, demo, period


def sample():
    return Report(2024, "+08:00", "2025-01-01T00:00:00+08:00")


class Totals(unittest.TestCase):
    def test_daily_and_monthly(self):
        r = sample()
        for d in range(18):
            if d == 7:
                continue
            r.add(date(2024, 2, 22) + timedelta(days=d), "Pi", 10, 8, 1, "gpt-5.4")
        r.traces.update([date(2024, 2, 28), date(2024, 2, 29)])
        r.add("2024-03-01", "Claude Code", 6, 7, 8, "claude-opus-4-6", write=5)
        r.finish()
        self.assertEqual((r.days, r.active, r.gaps, len(r.traces)), (366, 17, 348, 1))
        self.assertEqual((r.streak, r.long_runs), (10, 2))
        self.assertEqual((r.months[1], r.months[2]), (133, 211))
        self.assertEqual(sum(r.weekdays), sum(r.totals))
        self.assertEqual(r.versions["claude-opus-4.6"], [1, 7, 5, 8])
        self.assertEqual(r.peak, date(2024, 3, 1))
        self.assertEqual(r.total, 344)

    def test_intervals(self):
        self.assertEqual(period(None, "-04:00", "2025-01-01T04:00:00Z")[0], 2024)
        self.assertEqual(period(None, "+08:00", "2024-12-31T16:00:01Z")[0], 2025)
        self.assertEqual(sample().last, date(2024, 12, 31))
        self.assertRaises(ValueError, Report, 2024, "UTC", "2023-09-10T00:00:00Z")
        self.assertRaises(ValueError, sample().finish)

    def test_roundtrip_and_conflicting_counters(self):
        r = demo()
        with tempfile.TemporaryDirectory() as home:
            f = Path(home) / "local.json"
            f.write_text(json.dumps(r.snapshot()))
            self.assertEqual(r.snapshot(), Report.load(f).snapshot())
            altered = r.snapshot()
            altered["usage"][0][3] += 1
            f.write_text(json.dumps(altered))
            self.assertRaises(ValueError, Report.load, f)
        self.assertRaises(ValueError, sample().add, "2024-01-01", "Pi", -1, 0, 1, "gpt-5.4")

    def test_data_driven_top_three(self):
        r = sample()
        for n, md in [
            (300, "claude-opus-4-6"),
            (200, "claude-sonnet-4-5"),
            (150, "gemini-3-flash"),
            (50, "deepseek-v4-flash"),
        ]:
            r.add("2024-02-29", "Testing", n, 0, 0, md)
        squad = cast(r.finish(), "model")
        self.assertEqual([c[1] for c in squad], ["Claude", "Claude", "Gemini"])
        self.assertNotEqual(squad[0][3], squad[1][3])
        self.assertEqual([c[1] for c in cast(r, "family")], ["Claude", "Gemini", "DeepSeek"])
        r.add("2024-02-29", "Testing", 500, 0, 0, "gpt-5.6-sol")
        self.assertEqual(cast(r.finish(), "model")[0][1], "GPT")
        self.assertGreaterEqual(len(ART), 8)

    def test_distinct_awards(self):
        r = sample()
        r.add("2024-01-01", "Pi", 120, 0, 1)
        one = title(r.finish())[0]
        r.add("2024-04-01", "Pi", 91_000_000_000, 50, 2)
        self.assertNotEqual(one, title(r.finish())[0])
        self.assertNotEqual(title(r)[0], title(demo())[0])

    def test_caption_uses_only_earned_milestones(self):
        r = sample()
        for i in range(19):
            r.add(
                date(2024, 1, 1) + timedelta(days=i),
                "Test",
                4_999_000_000,
                0,
                0,
                "gpt-5.4" if i < 9 else "gpt-5.5" if i < 16 else "gemini-3-flash",
            )
        s = caption(r.finish())
        self.assertIn("千亿预备役", s)
        self.assertIn("约 2,000 万", s)
        self.assertIn("GPT 包揽冠亚军", s)
        self.assertNotIn("包揽冠亚军", caption(r, "family"))
        r.add("2024-03-01", "Test", 20_000_000, 0, 0, "gpt-5.5")
        self.assertIn("就能凑够一千亿", caption(r.finish()))
        r.add("2024-03-02", "Test", 5_000_000_000, 0, 0, "gpt-5.4")
        self.assertNotIn("千亿预备役", caption(r.finish()))
        self.assertIn("模拟数据", caption(demo()))

    def test_handle(self):
        self.assertEqual(validate_handle("@小云-7"), "@小云-7")
        self.assertRaises(ValueError, validate_handle, "line\nbreak")
        self.assertRaises(ValueError, validate_handle, "/private/name")
        self.assertEqual(validate_handle(None), "")


class Costs(unittest.TestCase):
    def test_version_aliases_and_no_fuzzy_prices(self):
        for alias in (
            "claude-opus-4-6",
            "provider/claude-opus-4.6",
            "claude-4-6-opus",
            "claude-opus-4-6-20260201",
        ):
            self.assertEqual(canonical(alias), "claude-opus-4.6")
        self.assertEqual(canonical("gpt-5.4-secret-routing"), "gpt")
        self.assertEqual(canonical("private-company-route"), OTHER)
        self.assertNotEqual(canonical("gpt-5.3-codex-spark"), "gpt-5.3-codex")
        self.assertEqual(canonical("kimi-code/k3"), "kimi-k3")

    def test_four_price_buckets_and_missing(self):
        mt = 1_000_000
        result = quote({"claude-opus-4.6": [mt, mt, mt, mt], "unknown": [1, 0, 0, 0]})
        self.assertEqual(result.covered, 4 * mt)
        self.assertEqual(result.value, Decimal("36.75"))
        self.assertEqual(result.saved, Decimal("3.25"))
        self.assertIsNone(result.breakdown[-1][2])

    def test_explicit_zero_vs_unpriced(self):
        result = quote({"glm-4.7-flash": [1, 2, 3, 4], "unknown": [9, 9, 9, 9]})
        self.assertEqual(result.covered, 10)
        self.assertEqual(result.value, 0)
        self.assertEqual(quote({"unknown": [1, 2, 3, 4]}).covered, 0)

    def test_custom_card(self):
        rates = book()
        with tempfile.TemporaryDirectory() as home:
            f = Path(home) / "local.json"
            rates["rates"]["gpt-5.4"] = [2, 1, 2, 3]
            f.write_text(json.dumps(rates))
            self.assertEqual(quote({"gpt-5.4": [25, 100, 5, 80]}, f).value, Decimal("0.0004"))
            rates["rates"]["gpt-5.4"][0] = -5
            f.write_text(json.dumps(rates))
            self.assertRaises(ValueError, book, f)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as home:
            f = Path(home) / "local.csv"
            f.write_text(
                "date,client,model,input,cache_write,cache_read,output\n"
                "2024-02-01,Custom,gpt-5.4,10,3,20,5\n"
            )
            r = sample().read_csv(f)
            self.assertEqual(r.total, 35)
            self.assertEqual(r.versions["gpt-5.4"], [7, 20, 3, 5])
            f.write_text(
                "date,client,model,input,cache_write,cache_read,output\n"
                "2024-02-01,Custom,gpt-5.4,1,3,20,5\n"
            )
            self.assertRaises(ValueError, sample().read_csv, f)
