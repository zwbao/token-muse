"""Private snapshots from independent machines. All data here is synthetic."""

import json
import sys
import tempfile
import unittest
import zipfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from muse.errors import InputError  # noqa: E402
from muse.merge import calendar_matches, combine  # noqa: E402
from muse.pricing import quote  # noqa: E402
from muse.report import Report  # noqa: E402


def add(r, stamp, n, model="gpt-5.4"):
    dt = datetime.fromisoformat(stamp).replace(tzinfo=r.start.tzinfo)
    r.add(dt.date(), "Local", n, 2 * n, n, model, write=n // 2, ts_ms=int(dt.timestamp() * 1000))


def devices():
    a = Report(2024, "+08:00", "2024-03-01T00:02")
    b = Report(2024, "+08:00", "2024-03-02T00:00")
    add(a, "2024-02-29T23:59", 8)
    add(a, "2024-03-01T00:01", 4)
    add(b, "2024-02-28T12:00", 3)
    add(b, "2024-02-29T23:56", 6, "claude-opus-4-6")
    a.traces.update([date(2024, 2, 1), date(2024, 2, 28)])
    b.traces.update([date(2024, 2, 1), date(2024, 3, 1)])
    a.evaluations = (1, 16)
    b.evaluations = (1, 12)
    return a.finish(), b.finish()


class Merge(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.a, self.b = devices()

    def read(self, data):
        path = self.root / "snapshot.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return Report.load(path)

    def test_amounts_add_days_and_intervals_unite(self):
        a, b = self.a, self.b
        merged = combine([a, b])
        self.assertEqual(merged.total, 84)
        self.assertEqual(merged.totals, [21, 42, 21])
        self.assertEqual(merged.versions["gpt-5.4"], [8, 30, 7, 15])
        self.assertEqual(merged.records, 4)
        self.assertEqual(merged.evaluations, (2, 28))
        self.assertEqual(merged.active_bins, 3)
        self.assertEqual(merged.active, 3)
        self.assertEqual(merged.streak, 3)
        self.assertEqual(merged.peak, date(2024, 2, 29))
        self.assertEqual(merged.traces, {date(2024, 2, 1)})
        self.assertEqual(merged.end, b.end)
        self.assertEqual(merged.earliest_end, a.end)
        self.assertTrue(a.tail)
        self.assertFalse(merged.tail)
        self.assertEqual(merged.snapshot(), combine([b, a]).snapshot())
        self.assertEqual(merged.snapshot(), self.read(merged.snapshot()).snapshot())
        self.assertEqual(quote(merged.versions).value, sum(quote(x.versions).value for x in (a, b)))
        self.assertEqual(a.active_bins + b.active_bins, 4)

    def test_baseline_preserves_intervals_and_origin(self):
        merged = combine([self.a, self.b])
        newer = Report(2024, "+08:00", "2024-03-04")
        newer.add_base(self.read(merged.snapshot()))
        add(newer, "2024-03-03T09:15", 5)
        self.assertEqual(newer.finish().active_bins, 4)
        self.assertEqual(newer.parts, merged.parts)
        self.assertEqual(newer.earliest_end, self.a.end)
        self.assertEqual(self.read(newer.snapshot()).total, 104)
        self.assertEqual(merged.total, 84)
        with self.assertRaises(InputError):
            combine([newer, self.a])

    def test_legacy_scalar_duration_has_no_false_union(self):
        raw = self.a.snapshot()
        del raw["active_bin_ids"]
        for known in (True, False):
            if not known:
                raw.update(active_bins=0, tail=False)
            old = self.read(raw)
            self.assertEqual(old.active_bins, 2 if known else 0)
            result = self.read(combine([old, self.b]).snapshot())
            self.assertTrue(result.time_unknown)
            self.assertEqual(result.active_bins, 0)
            self.assertNotIn("active_bin_ids", result.snapshot())
            self.assertEqual((result.total, result.active), (84, 3))

    def test_reject_sample_repeat_and_duplicate_day(self):
        a, b = self.a, self.b
        merged = self.read(combine([a, b]).snapshot())
        for inputs in ([], [a], [a, self.read(a.snapshot())], [merged, b], [merged, merged]):
            with self.assertRaises(InputError):
                combine(inputs)
        copied = self.read(a.snapshot())
        add(copied, "2024-02-22T00:00", 7)
        with self.assertRaisesRegex(InputError, "相同日期"):
            combine([copied.finish(), a])
        b.sample = True
        with self.assertRaisesRegex(InputError, "示例"):
            combine([a, b])

    def test_timezones_and_calendar_year(self):
        self.assertFalse(calendar_matches(self.a, Report(2023, "+08:00", "2023-10-01")))
        with self.assertRaisesRegex(InputError, "时区"):
            combine([self.a, Report(2024, "UTC", "2024-02-29")])
        try:
            for name in ("Asia/Shanghai", "Asia/Taipei", "America/New_York"):
                ZoneInfo(name)
        except ZoneInfoNotFoundError:
            self.skipTest("IANA data unavailable")
        self.assertTrue(
            calendar_matches(
                Report(2024, "Asia/Shanghai", "2025-01-01"),
                Report(2024, "Asia/Taipei", "2025-01-01"),
            )
        )
        self.assertFalse(
            calendar_matches(
                Report(2024, "America/New_York", "2025-01-01"), Report(2024, "-05:00", "2025-01-01")
            )
        )

    def test_archive_only_reads_one_snapshot_in_place(self):
        bundle = self.root / "kit.zip"
        with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("kit/snapshot-A.json", json.dumps(self.a.snapshot()))
            z.writestr("__MACOSX/snapshot-A.json", "ignore")
            z.writestr("kit/scripts/run", "exit 47")
            z.writestr("kit/README.md", "ignored")
            z.writestr("kit/prices.json", "ignored")
        self.assertEqual(Report.load(bundle).snapshot(), self.a.snapshot())
        self.assertEqual(list(self.root.iterdir()), [bundle])
        with zipfile.ZipFile(bundle, "a") as z:
            z.writestr("snapshot.json", json.dumps(self.b.snapshot()))
        with self.assertRaisesRegex(InputError, "唯一"):
            Report.load(bundle)
        with zipfile.ZipFile(bundle, "w") as z:
            z.writestr("unrelated.json", json.dumps(self.a.snapshot()))
        with self.assertRaises(InputError):
            Report.load(bundle)
        bundle.write_bytes(b"broken")
        with self.assertRaises(InputError):
            Report.load(bundle)

    def test_invalid_metadata_and_duplicate_intervals(self):
        data = self.a.snapshot()
        bins = data["active_bin_ids"]
        for patch in [
            {"active_bin_ids": [bins[0], bins[0]]},
            {"active_bin_ids": bins[:1]},
            {"active_bin_ids": [0, bins[1]]},
            {"active_bin_ids": [bins[0] - 576, bins[1]]},
            {"tail": False},
            {"time_unknown": True},
            {"parts": ["0" * 64] * 2},
            {"usage": data["usage"] * 2},
            {"versions": []},
            {"year": None},
            {"timezone": ""},
            {"parts": ["0" * 64, "1" * 64], "earliest_until": "2024-03-10"},
        ]:
            with self.subTest(field=list(patch)), self.assertRaises(InputError):
                self.read({**data, **patch})
